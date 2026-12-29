import re
from typing import Any

SECTION_HEADER_RE = re.compile(
    r"^\s*(?:\d+\s*\.?\s*)?(?:[IVXLC]+\.?\s*)?(?:kaynakça|kaynaklar|kaynak\s*/\s*kaynaklar|bibliyografya|kaynaklar/bibliyografya|references?|bibliography|works? cited|source list|bibliography)\b(?!\s*\.)",
    re.IGNORECASE | re.MULTILINE,
)
AUTHOR_YEAR_RE = re.compile(r"\(([A-Za-zÇĞİÖŞÜçğıöşü][\w.\-]+(?:\s+(?:et al\.?|and))?(?:,\s*(?:et al\.?|and))*\s*,?\s*(1[5-9]\d{2}|20\d{2})[a-z]?)\)")
YEAR_RE = re.compile(r"\b(1[5-9]\d{2}|20\d{2})\b")
DOI_RE = re.compile(r"(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)")
NUMBERED_CITE_RE = re.compile(r"\[(\d+(?:\s*[-,]\s*\d+)?)\]")


def _clean(t: str) -> str:
    return re.sub(r"\s+", " ", t or "").strip()


def _structural_reference_section(text: str) -> str:
    """Başlık bulunamazsa: yıl + yazar yapısına sahip satırları kaynakça girişi say."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    ref_lines = []
    for line in lines:
        if not re.search(r"\b(?:19|20)\d{2}\b", line):
            continue
        looks_like_ref = (
            re.search(r"(?:^|[.;]\s+)\(?\s*(?:19|20)\d{2}", line)  # yıl başında
            or re.search(r"^[A-Za-zÇĞİÖŞÜçğıöşü][\w.\-]+(?:\s+[A-Za-zÇĞİÖŞÜçğıöşü][\w.\-]+){0,2}\s*,", line)  # yazar, ...
            or DOI_RE.search(line)  # DOI var
        )
        if looks_like_ref:
            ref_lines.append(line)
    if len(ref_lines) < 2:
        return ""
    return "\n".join(ref_lines)


def extract_reference_section(text: str) -> tuple[str, str]:
    m = SECTION_HEADER_RE.search(text)
    if m:
        section = text[m.start():]
        # Sonraki büyük bölüme kadar kes
        nxt = re.search(r"\n\s*(?:dipnotlar?|notlar?|abstract|sözlük|index|özgeçmiş)\b", section[30:], re.IGNORECASE)
        if nxt:
            section = section[:30 + nxt.start()]
        return section.strip(), "başlık"
    # Başlık bulunamazsa yapısal tespiti dene
    structural = _structural_reference_section(text)
    return structural, ("yapı" if structural else "yok")


def _split_references(section: str) -> list[str]:
    lines = [l.strip() for l in section.splitlines()]
    entries: list[str] = []
    buf = ""
    for line in lines:
        if not line:
            # Sayfa sonu / boş satır giriş sınırına karışmasın; giriş sınırı
            # yalnızca [n] veya baş harf satırıyla belirlenir.
            continue
        if SECTION_HEADER_RE.search(line):
            if buf and buf.strip():
                entries.append(buf.strip())
                buf = ""
            continue
        # Numaralı giriş: [1] ... — satır başına numara, giriş sınırı
        if re.match(r"^\[\d+\]\s*", line):
            if buf.strip() and not re.match(r"^\[\d+\]$", buf.strip()):
                entries.append(buf.strip())
            buf = line
            continue
        # Yalnız "[n]" satırı: bir sonraki satırla birleştir (PyMuPDF ayırır)
        if re.match(r"^\[\d+\]$", buf.strip()):
            buf = f"{buf} {line}".strip()
            continue
        # Yeni giriş: baş harf (örn. "K. Kotan, ...") veya yıl ile başlayan satır
        if (re.match(r"^[A-Za-zÇĞİÖŞÜçğıöşü]\.\s", line)
                or re.match(r"^\s*(?:19|20)\d{2}\b", line)):
            if buf.strip():
                entries.append(buf.strip())
            buf = line
            continue
        # Uzun satırları giriş sınırına göre böl
        if len(line) > 150 and re.search(r"\b(?:19|20)\d{2}\b", line):
            parts = re.split(
                r"(?=[A-Za-zÇĞİÖŞÜçğıöşü][\w.\-]+(?:\s+[A-Za-zÇĞİÖŞÜçğıöşü][\w.\-]+){0,2}\s*(?:,\s*)?\(?\s*(?:19|20)\d{2}\b)",
                line,
            )
            parts = [p.strip() for p in parts if len(p.strip()) >= 15]
            if len(parts) >= 2:
                for part in parts:
                    entries.append(part)
                continue
        buf = f"{buf} {line}".strip()
        if len(buf) > 200 and re.search(r"\.\s*$", buf):
            entries.append(buf)
            buf = ""
    if buf.strip():
        entries.append(buf.strip())
    return [e for e in entries if len(e) >= 20]


def _author_year_year_from_entry(entry: str) -> tuple[str | None, str | None]:
    stripped = re.sub(r"^\[\d+\]\s*", "", entry)
    year_m = YEAR_RE.search(stripped)
    year = year_m.group(1) if year_m else None
    author = None
    m = re.match(r"^([A-Za-zÇĞİÖŞÜçğıöşü][\w.\-]+(?:\s+[A-Za-zÇĞİÖŞÜçğıöşü][\w.\-]+){0,2})", stripped)
    if m:
        author = m.group(1).strip()
    return author, year


def _normal_key(author: str | None, year: str | None) -> str | None:
    if not author or not year:
        return None
    surname = author.split()[0].lower()
    return f"{surname}|{year}"


def extract_in_text_citations(text: str) -> list[dict]:
    cites = []
    for m in AUTHOR_YEAR_RE.finditer(text):
        content = m.group(1)
        year_m = YEAR_RE.search(content)
        year = year_m.group(1) if year_m else None
        author_part = content[:year_m.start()] if year_m else content
        author_part = _clean(author_part.replace(",", " "))
        author_part = re.sub(r"\s*(?:et al\.?|and)\s*", " ", author_part, flags=re.IGNORECASE)
        author_part = _clean(author_part)
        cites.append({"raw": m.group(0), "author": author_part, "year": year})
    # Numaralı atıflar [1], [2,3], [1-3] — her numara ayrı atıf
    for m in NUMBERED_CITE_RE.finditer(text):
        inner = m.group(1).strip()
        nums: list[int] = []
        if "-" in inner:
            a, b = inner.split("-", 1)
            try:
                nums = list(range(int(a), int(b) + 1))
            except ValueError:
                nums = [int(a)] if a.strip().isdigit() else []
        else:
            for part in inner.split(","):
                part = part.strip()
                if part.isdigit():
                    nums.append(int(part))
        for n in nums:
            cites.append({"raw": f"[{n}]", "author": "numara", "year": None, "num": n})
    return cites


def detect_style(text: str, references: list[str]) -> str:
    section_has_numbered = bool(NUMBERED_CITE_RE.search(text))
    if section_has_numbered:
        return "IEEE/Vancouver (numaralı atıf tespit edildi)"
    if any(DOI_RE.search(r) for r in references):
        if any(re.search(r"\b(?:et al|and)\b", r, re.IGNORECASE) for r in references):
            return "APA (DOI tespit edildi)"
        return "Vancouver (DOI tespit edildi)"
    if any(re.search(r"\(\d{4}", r) for r in references):
        return "APA (yazar, yıl)"
    if any(re.search(r"\b(?:et al|and)\b", r, re.IGNORECASE) for r in references):
        return "MLA/APA (yazar, et al.)"
    return "bilinmiyor"


def analyze_references(text: str) -> dict[str, Any]:
    section, section_source = extract_reference_section(text)
    references = _split_references(section)
    ref_items = []
    for raw in references:
        author, year = _author_year_year_from_entry(raw)
        num_m = re.match(r"^\[(\d+)\]", raw)
        key = f"num|{num_m.group(1)}" if num_m else _normal_key(author, year)
        ref_items.append({"raw": raw, "author": author, "year": year, "key": key})

    in_text = extract_in_text_citations(text)
    text_keys = set()
    for c in in_text:
        if c.get("num") is not None:
            text_keys.add(f"num|{c['num']}")
        else:
            surname = c["author"].split()[0].lower() if c["author"] else None
            if surname and c["year"]:
                text_keys.add(f"{surname}|{c['year']}")

    ref_keys = {r["key"] for r in ref_items if r["key"]}

    matched = [r for r in ref_items if r["key"] and r["key"] in text_keys]
    in_text_missing = [c for c in in_text
                       if (c.get("num") is not None and f"num|{c['num']}" not in ref_keys)
                       or (c.get("num") is None and c["author"] != "numara"
                           and _normal_key(c["author"], c["year"]) not in ref_keys)]
    bibliography_missing = [r for r in ref_items
                            if r["key"] and r["key"] not in text_keys]

    return {
        "section_found": bool(section),
        "section_source": section_source,
        "style": detect_style(text, references),
        "reference_count": len(ref_items),
        "in_text_citation_count": len(in_text),
        "references": [{"raw": r["raw"], "author": r["author"], "year": r["year"]} for r in ref_items],
        "in_text_citations": in_text,
        "matched_count": len(matched),
        "in_text_without_bibliography": [c["raw"] for c in in_text_missing],
        "bibliography_without_text": [r["raw"] for r in bibliography_missing],
        "notes": [
            (f"Kaynakça bölümü başlıktan değil yapısal analizden tespit edildi; manuel doğrulama önerilir." if section_source == "yapı" else "Kaynakça bölümü başlıktan tespit edildi."),
            "Kaynakça ve atıf analizi aday (heuristic) yöntemle yapılır; tam doğrulama için insan incelemesi önerilir.",
            "Bibliyografik bilgiler (yazar, yıl, başlık, DOI) eksikse dönüşümler otomatik yapılamaz.",
            "Stil tespiti yalnızca adaydır; gerçek şekil manuel doğrulanmalıdır.",
        ],
    }
