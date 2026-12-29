import io
import re

import pymupdf


def _clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text(file_name: str, data: bytes) -> str:
    lower = file_name.lower()
    if lower.endswith(".pdf"):
        return _extract_pdf(data)
    if lower.endswith((".txt", ".md", ".markdown", ".text")):
        return _extract_txt(data)
    if lower.endswith(".docx"):
        return _extract_docx(data)
    # Son çare: düz metin olarak dene
    return _extract_txt(data)


def _extract_pdf(data: bytes) -> str:
    with pymupdf.open(stream=io.BytesIO(data), filetype="pdf") as doc:
        parts = [page.get_text() for page in doc]
    return _clean_text("\n".join(parts))


def _extract_txt(data: bytes) -> str:
    try:
        return _clean_text(data.decode("utf-8", errors="replace"))
    except Exception:
        return _clean_text(data.decode("latin-1", errors="replace"))


def _extract_docx(data: bytes) -> str:
    # python-docx bağımlılığı yerine zip + XML ile minimal çıkarım
    import zipfile
    import xml.etree.ElementTree as ET

    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        if "word/document.xml" not in zf.namelist():
            raise ValueError("DOCX dosyasında word/document.xml bulunamadı")
        with zf.open("word/document.xml") as f:
            tree = ET.parse(f)
    texts = []
    for p in tree.getroot().iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
        para = "".join(t.text or "" for t in p.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"))
        if para.strip():
            texts.append(para)
    return _clean_text("\n".join(texts))


def word_count(text: str) -> int:
    return len(re.findall(r"\S+", text))
