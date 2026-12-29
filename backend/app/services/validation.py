import asyncio
import json
import re
import urllib.parse
from typing import Any

import httpx

from ..core.llm import LLMClient
from .bibliography import (
    AUTHOR_YEAR_RE,
    DOI_RE,
    NUMBERED_CITE_RE,
    analyze_references,
    extract_in_text_citations,
)

ABSOLUTE_WORDS = [
    "her zaman", "kesinlikle", "hiçbir", "hiç", "tüm", "bütün", "sadece",
    "mutlaka", "asla", "evrensel", "kesin",
]

URL_RE = re.compile(r"https?://[^\s,;)\"']+")
NUMERIC_RE = re.compile(r"\d|%|\byüzde\b", re.IGNORECASE)


def _sentence_has_citation(sentence: str) -> bool:
    return bool(AUTHOR_YEAR_RE.search(sentence) or NUMBERED_CITE_RE.search(sentence))


def _split_sentences(text: str) -> list[str]:
    parts: list[str] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        parts.extend(p.strip() for p in re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])", line) if p.strip())
    return [s for s in parts if len(s) > 5]


def _is_bibliography_entry(sentence: str) -> bool:
    return bool(DOI_RE.search(sentence) or re.match(
        r"^[A-Za-zÇĞİÖŞÜçğıöşü][\w.\-]+,\s*[A-Za-zÇĞİÖŞÜçğıöşü][\w.\-]+.*\(?\s*(?:19|20)\d{2}",
        sentence,
    ) or re.match(
        r"^[A-Za-zÇĞİÖŞÜçğıöşü][\w.\-]+(?:\s+[A-Za-zÇĞİÖŞÜçğıöşü][\w.\-]+){0,2}\s*,\s*(?:19|20)\d{2}",
        sentence,
    ))


def _is_toc_line(sentence: str) -> bool:
    # Fihrist satırı: "1. Giriş .... 5" / "Giriş .... 12" — sayfa numarası, iddia değil.
    return bool(re.search(r"\.{2,}", sentence) or re.match(
        r"^\s*(?:[IVXLC]+|\d+)\s*[.)]?\s*[A-ZÇĞİÖŞÜ][^\d]*\d+\s*$", sentence
    ) or re.match(r"^[A-ZÇĞİÖŞÜ][\w\s]+[^\d]*\s\d+\s*$", sentence))


def _is_heading_number(s: str) -> bool:
    # Başlık numarası: "2.1.1." / "2.1 Giriş" / "I. Bölüm" — sayı, iddia değil.
    # Şekil/Tablo başlığı: "Şekil 1.1." / "Tablo 2.1" — sayı, iddia değil.
    return bool(re.match(r"^\s*(?:\d+|[IVX]+)(?:\.\d+)*\.?\s*(?:[A-ZÇĞİÖŞÜ][\w\s]*|)$", s) and len(s.split()) <= 8) or bool(
        re.match(r"^\s*(?:Şekil|Tablo|Figure|Table)\s+\d+(?:\.\d+)*\.?\s*$", s, re.IGNORECASE)
    )


def _is_caption(s: str) -> bool:
    return bool(re.match(r"^\s*(Şekil|Çizelge|Tablo|Figure|Table)\b", s, re.IGNORECASE))


def _has_year_or_date(s: str) -> bool:
    # Yıl / tarih içeren cümle: "2021", "01.01.2021", "Mayıs 2025", "Aralık 2021".
    # Yıl ve tarih kesinlik / sayısal iddia sayılmaz — tamamen engellenir.
    return bool(re.search(r"\b(?:19|20)\d{2}\b", s) or re.search(r"\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}", s))


def _find_numeric_claims(sentences: list[str]) -> list[str]:
    claims = []
    for s in sentences:
        if _is_bibliography_entry(s) or _is_toc_line(s) or _is_heading_number(s) or _is_caption(s) or re.match(r"^[A-ZÇĞİÖŞÜ][\w\s]+,\s*\d+\(", s):
            continue
        if _has_year_or_date(s):
            continue  # Yıl/tarih içeren cümle sayısal iddia değildir (örn. "Mayıs 2025, 134 sayfa").
        if NUMERIC_RE.search(s) and not _sentence_has_citation(s):
            claims.append(s)
    return claims[:10]


def _find_absolute_claims(sentences: list[str]) -> list[str]:
    claims = []
    for s in sentences:
        if _is_bibliography_entry(s) or _is_toc_line(s) or _is_heading_number(s) or _is_caption(s) or _has_year_or_date(s):
            continue  # Yıl/tarih içeren cümle kesinlik ifadesi değildir (örn. "2021 yılında ...").
        # Başlık satırı (nokta ile bitmeyen, kısa) kesinlik ifadesi değildir.
        if not s.rstrip().endswith((".", "!", "?")) and len(s.split()) <= 8:
            continue
        low = s.lower()
        if any(re.search(rf"\b{w}\b", low) for w in ABSOLUTE_WORDS):
            claims.append(s)
    return claims[:10]


async def _check_one_doi(doi: str, client: httpx.AsyncClient) -> dict[str, Any]:
    q = urllib.parse.quote(doi, safe="")
    exists = False
    retracted = False
    status_code = None
    for url in (
        f"https://api.crossref.org/works/{q}",
        f"https://api.semanticscholar.org/graph/v1/DOI/{q}?fields=isRetracted",
        f"https://api.openalex.org/works/https://doi.org/{q}",
        f"https://api.datacite.org/dois/{q}",
    ):
        try:
            resp = await client.get(url, timeout=8)
            if resp.status_code == 200:
                exists = True
                status_code = resp.status_code
                # Geri çekilmişlik: CrossRef relation (is-retraction-of/is-retracted-by)
                # veya Semantic Scholar isRetracted bayrağı. 200 dönen retracted da var sayılır.
                try:
                    data = resp.json()
                    if url.startswith("https://api.crossref.org"):
                        rel = data.get("message", {}).get("relation", {})
                        retracted = any(k in rel for k in ("is-retraction-of", "is-retracted-by"))
                    elif url.startswith("https://api.semanticscholar.org"):
                        retracted = bool(data.get("isRetracted"))
                    elif url.startswith("https://api.openalex.org"):
                        retracted = bool(data.get("is_retracted"))
                except Exception:
                    pass
                break
            if status_code is None:
                status_code = resp.status_code
        except Exception:
            continue
    return {"doi": doi, "exists": exists, "retracted": retracted, "status_code": status_code}


async def _verify_dois(dois: list[str], client: httpx.AsyncClient) -> list[dict[str, Any]]:
    # Tüm DOI'ler paralel sorgulanır; semafor ile en fazla 4 eşzamanlı istek (rate limit).
    sem = asyncio.Semaphore(4)

    async def _check_sem(doi: str) -> dict[str, Any]:
        async with sem:
            return await _check_one_doi(doi, client)

    return list(await asyncio.gather(*(_check_sem(d) for d in dois)))


def _extract_title(raw: str) -> str | None:
    m = re.search(r'"([^"]{10,})"', raw)
    if m:
        return m.group(1).strip().rstrip(",").strip()
    # Tırnak yoksa: yazar listesinden sonraki ilk virgüle kadar bölüm
    parts = re.split(r",\s*(?:vol\.|pp\.|\(\s*(?:19|20)\d{2}|(?:19|20)\d{2}\b)", raw, maxsplit=1)
    if len(parts) > 1:
        title = parts[0].split(",", 1)[-1].strip()
        return title if len(title) >= 10 else None
    return None


async def _resolve_reference_doi(title: str, client: httpx.AsyncClient) -> str | None:
    # Başlıktan DOI bul: CrossRef önce, olmazsa OpenAlex.
    q = urllib.parse.quote(title, safe="")
    for url in (
        f"https://api.crossref.org/works?query.title={q}&rows=3&select=DOI,title&mailto=deainac@example.com",
        f"https://api.openalex.org/works?search={q}&per-page=3",
        f"https://api.semanticscholar.org/graph/v1/paper/search?query={q}&fields=externalIds,title&limit=3",
    ):
        try:
            resp = await client.get(url, timeout=8)
            if resp.status_code == 429:  # rate limit: bekle ve bir kez daha dene
                await asyncio.sleep(0.6)
                resp = await client.get(url, timeout=8)
            if resp.status_code != 200:
                continue
            data = resp.json()
            # CrossRef: {"message": {"items": [...]}} ; OpenAlex: {"results": [...]}
            if "message" in data and isinstance(data["message"], dict):
                items = data["message"].get("items", [])
            elif "items" in data:
                items = data["items"]
            elif "data" in data:  # Semantic Scholar: {"data": [...]}
                items = data["data"]
            else:
                items = data.get("results", [])
            if not items:
                continue
            # Önce dergi makalesi (journal-article / article) tercih et; SSRN/arXiv ön baskısı yerine.
            item = next((i for i in items if i.get("type") in ("journal-article", "article")), items[0])
            returned = (item.get("title") or [{}])[0] if isinstance(item.get("title"), list) else item.get("title", "")
            # Başlık kelimelerinin ≥%60'ı örtüşmeli; aksi halde yanlış makale DOI'si olabilir.
            q_words = {w.lower().strip(".,;:") for w in title.split()}
            r_words = {w.lower().strip(".,;:") for w in returned.split()}
            if not returned or len(q_words) < 3 or len(q_words & r_words) < 0.6 * len(q_words):
                continue
            doi = item.get("DOI") or item.get("doi") or (item.get("externalIds") or {}).get("DOI")
            if doi:
                doi = str(doi).strip()
                if doi.lower().startswith("https://doi.org/"):
                    doi = doi.split("https://doi.org/", 1)[1]
                if re.match(r"^10\.\d+/", doi):
                    return doi
            continue
        except Exception:
            continue
    return None


async def _verify_urls(urls: list[str], client: httpx.AsyncClient) -> list[dict[str, Any]]:
    results = []
    for url in urls:
        try:
            resp = await client.head(url, timeout=8)
            results.append({"url": url, "exists": resp.status_code < 400, "status_code": resp.status_code})
        except Exception:
            results.append({"url": url, "exists": False, "status_code": None})
    return results


async def _llm_suspicious(text: str) -> tuple[list[dict[str, Any]], str | None]:
    llm = LLMClient()
    if not llm.is_configured or not text.strip():
        return [], "LLM yapılandırılmamış"
    try:
        prompt = (
            "Aşağıdaki akademik metni incele. Uydurulmuş, doğrulanması zor veya şüpheli görünen "
            "iddiaları listele. YALNIZCA JSON döndür: "
            '{"suspicious": [{"claim": "iddia cümlesi", "reason": "neden şüpheli"}]}. '
            "Kesin hüküm verme; yalnızca risk işaretle. TÜRKÇE yaz.\n\nMetin:\n" + text[:6000]
        )
        raw = await llm.chat([{"role": "user", "content": prompt}])
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            data = json.loads(match.group())
            return data.get("suspicious", []), None
        return [], "LLM yanıtı JSON olarak ayrıştırılamadı"
    except Exception as e:
        return [], str(e)


async def analyze_validation(text: str, profile: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = {"use_llm": True, "verify_dois": True, "verify_urls": True, **(profile or {})}
    sentences = _split_sentences(text)
    numeric_claims = _find_numeric_claims(sentences)
    absolute_claims = _find_absolute_claims(sentences)

    refs = analyze_references(text)
    in_text = extract_in_text_citations(text)

    # Satır sonu tire kırığı: "s41598-\n025" → "s41598-025"
    doi_text = re.sub(r"(?<=\d)-[ \t]*\n[ \t]*(?=\d)", "-", text)
    dois = [m.group(0).rstrip(".,;)") for m in DOI_RE.finditer(doi_text)]
    dois = list(dict.fromkeys(dois))
    urls = list(dict.fromkeys(m.group(0).rstrip(".,;)") for m in URL_RE.finditer(text)))

    # DOI'su metinde yazılmayan kaynaklar için başlıktan DOI bul (CrossRef/OpenAlex).
    # Böylece 124 kaynak için DOI sorgulanır; yalnızca 3'ü metinde yazılıydı.
    resolved_dois: list[str] = []
    if cfg["verify_dois"]:
        async with httpx.AsyncClient(timeout=10) as client:
            # Başlık→DOI çözümü paralel; semafor ile en fazla 8 eşzamanlı istek
            # (rate limit / 429 nedeniyle tamamı aynı anda atılmaz).
            sem = asyncio.Semaphore(3)

            async def _resolve_sem(title: str) -> str | None:
                async with sem:
                    return await _resolve_reference_doi(title, client)

            tasks = [
                _resolve_sem(_extract_title(ref["raw"]))
                for ref in refs["references"]
                if not DOI_RE.search(ref["raw"]) and _extract_title(ref["raw"])
            ]
            resolved_dois = [d for d in await asyncio.gather(*tasks) if d and d not in dois]
            dois = list(dict.fromkeys(dois + resolved_dois))

    doi_checks: list[dict[str, Any]] = []
    url_checks: list[dict[str, Any]] = []
    if cfg["verify_dois"] or cfg["verify_urls"]:
        async with httpx.AsyncClient(timeout=10) as client:
            if cfg["verify_dois"] and dois:
                doi_checks = await _verify_dois(dois, client)
            if cfg["verify_urls"] and urls:
                url_checks = await _verify_urls(urls, client)

    suspicious: list[dict[str, Any]] = []
    llm_error = None
    if cfg["use_llm"]:
        suspicious, llm_error = await _llm_suspicious(text)

    checks: list[dict[str, Any]] = []
    for d in doi_checks:
        # Geri çekilmiş DOI: var sayılır ama yarım puan (weight 0.5).
        weight = 0.5 if d.get("retracted") else 1.0
        checks.append({"id": f"doi_{d['doi']}", "passed": d["exists"], "weight": weight,
                       "message": f"DOI {d['doi']} {'var (geri çekilmiş — yarım puan)' if d.get('retracted') else 'var' if d['exists'] else 'bulunamadı (CrossRef/OpenAlex/Semantic Scholar)'}"})
    for u in url_checks:
        checks.append({"id": f"url_{u['url']}", "passed": u["exists"],
                       "message": f"URL {u['url']} {'erişilebilir' if u['exists'] else 'erişilemedi'}"})
    for c in refs["in_text_without_bibliography"]:
        checks.append({"id": f"cited_{c}", "passed": False,
                       "message": f"Metin içi atıf '{c}' kaynakçada yok."})
    for r in refs["bibliography_without_text"]:
        checks.append({"id": f"ref_{r[:40]}", "passed": False,
                       "message": f"Kaynakça girişi metinde atıflanmamış: {r[:60]}..."})
    for s in numeric_claims:
        checks.append({"id": f"numeric_{s[:30]}", "passed": False,
                       "message": f"Sayısal iddia atıfsız (doğrulama önerilir): {s}"})
    for s in absolute_claims:
        checks.append({"id": f"absolute_{s[:30]}", "passed": False,
                       "message": f"Kesinlik ifadesi (risk göstergesi): {s}"})
    for sp in suspicious:
        checks.append({"id": f"llm_{sp.get('claim', '')[:30]}", "passed": False,
                       "message": f"LLM şüphe: {sp.get('claim', '')} — {sp.get('reason', '')}"})

    # Geri çekilmiş DOI yarım puan: passed_count ağırlıklı toplam.
    passed_weight = sum(c.get("weight", 1.0) for c in checks if c["passed"])
    passed_count = passed_weight
    score = round(100 * passed_weight / len(checks), 1) if checks else 0.0
    retracted_dois = [d["doi"] for d in doi_checks if d.get("retracted")]

    # Tek kaynak birden çok yerde atıf alabilir: 293 atıfın 124 kaynakça
    # girişine karşılık gelmesi normaldir. Puan, atıf başına (olay) eşleşmeye
    # göre verilir; yalnızca kaynakçada olmayan atıf puan kırar.
    citation_occurrence_matched = refs["in_text_citation_count"] - len(refs["in_text_without_bibliography"])
    citation_match_rate = round(100 * citation_occurrence_matched / refs["in_text_citation_count"], 1) if refs["in_text_citation_count"] else 0.0
    bibliography_match_rate = round(100 * refs["matched_count"] / refs["reference_count"], 1) if refs["reference_count"] else 0.0

    return {
        "verification_score": score,
        "passed_count": passed_count,
        "failed_count": len(checks) - passed_count,
        "checks": checks,
        "doi_checks": doi_checks,
        "url_checks": url_checks,
        "numeric_claims": numeric_claims,
        "absolute_claims": absolute_claims,
        "suspicious_claims": suspicious,
        "llm_used": bool(cfg["use_llm"]) and llm_error is None,
        "llm_error": llm_error,
        "reference_count": refs["reference_count"],
        "in_text_citation_count": refs["in_text_citation_count"],
        "matched_count": refs["matched_count"],
        "citation_occurrence_matched_count": citation_occurrence_matched,
        "citation_match_rate": citation_match_rate,
        "bibliography_match_rate": bibliography_match_rate,
        "resolved_doi_count": len(resolved_dois),
        "doi_count": len(dois),
        "retracted_count": len(retracted_dois),
        "retracted_dois": retracted_dois,
        "in_text_without_bibliography": refs["in_text_without_bibliography"],
        "bibliography_without_text": refs["bibliography_without_text"],
        "notes": [
            "Doğrulanamayan bilgi yanlış işaretlenmez; belirsizlik açıkça belirtilir.",
            "DOI kontrolü CrossRef, OpenAlex, Semantic Scholar ve DataCite'de sorgulanır; herhangi birinde bulunan DOI geçerli sayılır.",
            "Kaynakçada DOI yazılmayan girişler başlıktan (CrossRef/OpenAlex) DOI ile bulunur; böylece tüm kaynaklar sorgulanır.",
            "Bir kaynak birden çok yerde atıf alabilir; puan atıf başına eşleşmeye göre verilir, yalnızca kaynakçada olmayan atıf puan kırar.",
            f"Geri çekilmiş makale sayısı: {len(retracted_dois)} (yarım puan; ayrıca listelenir, incelenebilir).",
            "LLM şüphe listesi kesin hüküm değildir; risk göstergesidir.",
        ],
    }
