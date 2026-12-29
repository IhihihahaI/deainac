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


def _find_numeric_claims(sentences: list[str]) -> list[str]:
    claims = []
    for s in sentences:
        if _is_bibliography_entry(s) or re.match(r"^[A-ZÇĞİÖŞÜ][\w\s]+,\s*\d+\(", s):
            continue
        if NUMERIC_RE.search(s) and not _sentence_has_citation(s):
            claims.append(s)
    return claims[:10]


def _find_absolute_claims(sentences: list[str]) -> list[str]:
    claims = []
    for s in sentences:
        low = s.lower()
        if any(re.search(rf"\b{w}\b", low) for w in ABSOLUTE_WORDS):
            claims.append(s)
    return claims[:10]


async def _verify_dois(dois: list[str], client: httpx.AsyncClient) -> list[dict[str, Any]]:
    results = []
    for doi in dois:
        try:
            resp = await client.head(f"https://api.crossref.org/works/{urllib.parse.quote(doi, safe='')}", timeout=8)
            results.append({"doi": doi, "exists": resp.status_code == 200, "status_code": resp.status_code})
        except Exception:
            results.append({"doi": doi, "exists": False, "status_code": None})
    return results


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

    # Satır sonu tire kırığı: "s41598-\n025" → "s41598-025"
    doi_text = re.sub(r"(?<=\d)-[ \t]*\n[ \t]*(?=\d)", "-", text)
    dois = [m.group(0).rstrip(".,;)") for m in DOI_RE.finditer(doi_text)]
    dois = list(dict.fromkeys(dois))
    urls = list(dict.fromkeys(m.group(0).rstrip(".,;)") for m in URL_RE.finditer(text)))

    doi_checks: list[dict[str, Any]] = []
    url_checks: list[dict[str, Any]] = []
    if cfg["verify_dois"] or cfg["verify_urls"]:
        async with httpx.AsyncClient(timeout=10) as client:
            if cfg["verify_dois"] and dois:
                doi_checks = await _verify_dois(dois, client)
            if cfg["verify_urls"] and urls:
                url_checks = await _verify_urls(urls, client)

    refs = analyze_references(text)
    in_text = extract_in_text_citations(text)

    suspicious: list[dict[str, Any]] = []
    llm_error = None
    if cfg["use_llm"]:
        suspicious, llm_error = await _llm_suspicious(text)

    checks: list[dict[str, Any]] = []
    for d in doi_checks:
        checks.append({"id": f"doi_{d['doi']}", "passed": d["exists"],
                       "message": f"DOI {d['doi']} {'var' if d['exists'] else 'bulunamadı (CrossRef)'}"})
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

    passed_count = sum(1 for c in checks if c["passed"])
    score = round(100 * passed_count / len(checks), 1) if checks else 0.0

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
        "in_text_without_bibliography": refs["in_text_without_bibliography"],
        "bibliography_without_text": refs["bibliography_without_text"],
        "notes": [
            "Doğrulanamayan bilgi yanlış işaretlenmez; belirsizlik açıkça belirtilir.",
            "DOI kontrolü CrossRef üzerinden yapılır; erişilemeyen DOI 'bulunamadı' sayılır.",
            "LLM şüphe listesi kesin hüküm değildir; risk göstergesidir.",
        ],
    }
