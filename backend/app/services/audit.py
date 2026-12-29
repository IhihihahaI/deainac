import re
from typing import Any

from .bibliography import analyze_references

# Varsayılan yapılandırılabilir denetim profili
DEFAULT_PROFILE: dict[str, Any] = {
    "abstract_min_words": 100,
    "abstract_max_words": 300,
    "keywords_min": 3,
    "keywords_max": 8,
    "min_word_count": 200,
    "mandatory_sections": ["Özet", "Giriş", "Yöntem", "Sonuç", "Kaynakça"],
    "expected_heading_order": ["Özet", "Anahtar Kelimeler", "Giriş", "Yöntem", "Bulgular", "Tartışma", "Sonuç", "Kaynakça"],
    "require_bibliography_section": True,
    "require_citation_match": True,
}

# Başlık satırı için yardımcı desenler
HEADING_LINE_RE = re.compile(
    r"^\s*(?:#{1,6}\s+|(?:[IVXLC]+|\d+)\s*[.)]\s+|[A-ZÇĞİÖŞÜ\d]+\s*[.)]\s+)?(.+)$"
)

# Özet / anahtar kelime başlıkları
ABSTRACT_HEADING_RE = re.compile(r"(?:özet|abstract|summary)", re.IGNORECASE)
KEYWORDS_HEADING_RE = re.compile(r"(?:anahtar kelimeler?|anahtar sözcükler?|keywords?|key words?)", re.IGNORECASE)


def _turkish_lower(text: str) -> str:
    """Türkçe büyük İ / küçük i farkını gideren küçük harf dönüşümü."""
    return text.replace("İ", "i").replace("I", "ı").lower()


def _normalize_heading(text: str) -> str:
    """Başlık metnini normalize et: markdown #, numaralandırma ve fazla boşlukları temizle."""
    t = text.strip()
    t = re.sub(r"^#{1,6}\s*", "", t)
    t = re.sub(r"^(?:[IVXLC]+|\d+)\s*[.)]\s*", "", t, flags=re.IGNORECASE)
    # "Anahtar Kelimeler: ..." gibi satır içi listelerde başlık yalnızca ':' öncesi kısım
    if ":" in t:
        t = t.split(":", 1)[0]
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _is_heading_line(line: str) -> bool:
    """Satırın başlık olma ihtimali: kısa, nokta ile bitmeyen, baş harf büyük veya tam büyük."""
    line = line.strip()
    if not line:
        return False
    if line.startswith("#"):
        return True
    if re.match(r"^(?:[IVXLC]+|\d+)\s*[.)]\s+", line, flags=re.IGNORECASE):
        return True
    # "Anahtar Kelimeler: ..." gibi ':' içeren başlık satırı
    if ":" in line and len(line.split(":", 1)[0].strip()) <= 40:
        return True
    if len(line) > 90:
        return False
    # Cümle sonu nokta, virgül, iki nokta varsa başlık değil
    if line.endswith((".", ",", ";", ":")):
        return False
    if not line[0].isalpha() and not line[0].isdigit():
        return False
    # Tam büyük harf başlık (ÖZET, GİRİŞ) veya baş harf büyük
    letters = [c for c in line if c.isalpha()]
    if letters and all(c.isupper() for c in letters):
        return True
    # Baş harf büyük ve kelime sayısı <= 8
    if line[0].isupper() and len(line.split()) <= 8:
        return True
    return False


def _detect_headings(text: str) -> list[dict[str, Any]]:
    """Metindeki başlıkları sırasıyla çıkar (markdown, numaralı ve kısa baş harfli satırlar)."""
    headings: list[dict[str, Any]] = []
    lines = text.splitlines()
    for i, raw in enumerate(lines):
        if _is_heading_line(raw):
            headings.append({
                "index": i,
                "raw": raw.strip(),
                "title": _normalize_heading(raw),
            })
    return headings


def _section_text_between(text: str, heading_index: int, next_heading_index: int | None) -> str:
    """Bir başlıktan sonraki başlığa kadar olan gövde metnini döndür."""
    lines = text.splitlines()
    end = next_heading_index if next_heading_index is not None else len(lines)
    return "\n".join(lines[heading_index + 1:end]).strip()


def _find_first_heading(headings: list[dict[str, Any]], pattern: re.Pattern) -> dict[str, Any] | None:
    for h in headings:
        if pattern.search(h["title"]):
            return h
    return None


def _heading_matches(heading_title: str, query: str) -> bool:
    """Başlık, sorgu ile eşleşiyor mu? (Türkçe-normalize küçük harf, içerme ve sözcük eşleşmesi)."""
    q = _turkish_lower(query.strip())
    t = _turkish_lower(heading_title)
    if q in t:
        return True
    # Örnek: "Kaynaklar" sorgusu "Kaynakça" başlığına da uymalı ve tersi
    keywords = {"kaynakça", "kaynaklar", "bibliography", "references"}
    if q in keywords and t in keywords:
        return True
    # "Giriş" vs "Giriş ve Amaç", "Sonuç" vs "Sonuç ve Öneriler"
    first_word = q.split()[0]
    if first_word and first_word in t.split():
        return True
    return False


def _extract_keywords_from_text(section_text: str) -> list[str]:
    """Anahtar kelime bölümünden virgülle ayrılmış listeyi çıkar."""
    # Satır satır: bir satır virgül içeriyorsa o satır liste olarak alınır
    for line in section_text.splitlines():
        line = line.strip()
        if "," in line and len(line.split(",")) >= 2:
            parts = [p.strip().rstrip(".") for p in line.split(",")]
            return [p for p in parts if p]
    # Tek satır tüm bölüm olabilir
    if "," in section_text:
        return [p.strip().rstrip(".") for p in section_text.split(",") if p.strip()]
    return []


def _check(id_: str, category: str, title: str, passed: bool, severity: str, message: str, detail: Any = None) -> dict[str, Any]:
    return {
        "id": id_,
        "category": category,
        "title": title,
        "passed": passed,
        "severity": severity,
        "message": message,
        "detail": detail,
    }


def analyze_audit(text: str, profile: dict[str, Any] | None = None) -> dict[str, Any]:
    """Yapılandırılabilir kural/standart denetimi çalıştır.

    Varsayılan profil: özet 100-300 kelime, 3-8 anahtar kelime,
    zorunlu bölümler ve beklenen başlık düzeni.
    """
    cfg = {**DEFAULT_PROFILE, **(profile or {})}
    headings = _detect_headings(text)
    checks: list[dict[str, Any]] = []

    # --- Özet kelime aralığı ---
    abstract_heading = _find_first_heading(headings, ABSTRACT_HEADING_RE)
    if abstract_heading is None:
        checks.append(_check("abstract_exists", "yapı", "Özet bölümü", False, "yüksek",
                             "Özet bölümü bulunamadı.", None))
    else:
        idx = headings.index(abstract_heading)
        next_idx = headings[idx + 1]["index"] if idx + 1 < len(headings) else None
        abstract_text = _section_text_between(text, abstract_heading["index"], next_idx)
        wc = len(abstract_text.split())
        checks.append(_check("abstract_word_count", "yapı", "Özet kelime sayısı",
                             cfg["abstract_min_words"] <= wc <= cfg["abstract_max_words"], "orta",
                             f"Özet {wc} kelime; aralık {cfg['abstract_min_words']}–{cfg['abstract_max_words']} kelime.",
                             {"word_count": wc, "min": cfg["abstract_min_words"], "max": cfg["abstract_max_words"]}))

    # --- Anahtar kelime sayısı ---
    kw_heading = _find_first_heading(headings, KEYWORDS_HEADING_RE)
    if kw_heading is None:
        checks.append(_check("keywords_exists", "yapı", "Anahtar kelimeler", False, "orta",
                             "Anahtar kelimeler bölümü bulunamadı.", None))
    else:
        idx = headings.index(kw_heading)
        next_idx = headings[idx + 1]["index"] if idx + 1 < len(headings) else None
        # "Anahtar Kelimeler: a, b, c" ise liste başlık satırının içinde
        if ":" in kw_heading["raw"]:
            kw_text = kw_heading["raw"].split(":", 1)[1].strip()
        else:
            kw_text = _section_text_between(text, kw_heading["index"], next_idx)
        kws = _extract_keywords_from_text(kw_text)
        checks.append(_check("keywords_count", "yapı", "Anahtar kelime sayısı",
                             cfg["keywords_min"] <= len(kws) <= cfg["keywords_max"], "orta",
                             f"{len(kws)} anahtar kelime bulundu; aralık {cfg['keywords_min']}–{cfg['keywords_max']}.",
                             {"keywords": kws}))

    # --- Zorunlu bölümler ---
    for required in cfg["mandatory_sections"]:
        found = any(_heading_matches(h["title"], required) for h in headings)
        checks.append(_check(f"section_{required}", "yapı", f"Zorunlu bölüm: {required}",
                             found, "orta", f"'{required}' bölümü {'var' if found else 'yok'}.", None))

    # --- Başlık düzeni ---
    order = cfg["expected_heading_order"]
    present = [h["title"] for h in headings if any(_heading_matches(h["title"], q) for q in order)]
    # Beklenen düzende olması gerekenlerin sırası doğru mu?
    expected_present = [q for q in order if any(_heading_matches(h["title"], q) for h in headings)]
    # present listesinde beklenen sıra ile karşılaştır (heading eşleşmesi üzerinden)
    seq = []
    for h in headings:
        for q in order:
            if _heading_matches(h["title"], q):
                seq.append(q)
                break
    in_order = seq == expected_present
    checks.append(_check("heading_order", "yapı", "Başlık düzeni", in_order, "orta",
                         f"Başlık sırası {'doğru' if in_order else 'beklenen düzene uymuyor'}.",
                         {"detected_order": seq, "expected_order": expected_present}))

    # --- Kaynakça standardı ---
    refs = analyze_references(text)
    if cfg["require_bibliography_section"]:
        checks.append(_check("bibliography_section", "kaynakça", "Kaynakça bölümü",
                             bool(refs["section_found"]), "yüksek",
                             f"Kaynakça bölümü {'bulundu' if refs['section_found'] else 'bulunamadı'} (kaynak: {refs['section_source']}).",
                             {"section_source": refs["section_source"]}))
    if cfg["require_citation_match"]:
        mismatch = refs["in_text_without_bibliography"] or refs["bibliography_without_text"]
        checks.append(_check("citation_match", "kaynakça", "Atıf–kaynakça uyumu",
                             not mismatch, "orta",
                             f"{refs['matched_count']}/{refs['in_text_citation_count']} metin içi atıf eşleşiyor; "
                             f"{len(mismatch)} uyumsuzluk var." if mismatch else f"Tüm atıflar ({refs['in_text_citation_count']}) kaynakçada eşleşiyor.",
                             {"matched": refs["matched_count"], "in_text_without": refs["in_text_without_bibliography"],
                              "bibliography_without": refs["bibliography_without_text"]}))

    # --- Toplam kelime sayısı (opsiyonel, düşük ağırlık) ---
    total_words = len(text.split())
    checks.append(_check("word_count", "yapı", "Toplam kelime sayısı",
                         total_words >= cfg["min_word_count"], "düşük",
                         f"Belge {total_words} kelime; en az {cfg['min_word_count']} kelime beklenir.",
                         {"word_count": total_words}))

    passed_count = sum(1 for c in checks if c["passed"])
    failed_count = len(checks) - passed_count
    score = round(100 * passed_count / len(checks), 1) if checks else 0.0

    return {
        "compliance_score": score,
        "passed_count": passed_count,
        "failed_count": failed_count,
        "checks": checks,
        "headings": [h["title"] for h in headings],
        "profile": cfg,
        "notes": [
            "Denetim sonucu risk göstergesidir; kesin ihlal kararı değildir.",
            "Kurallar yapılandırılabilir: profil JSON olarak değiştirilebilir.",
        ],
    }
