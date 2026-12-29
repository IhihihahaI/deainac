from fastapi import APIRouter, File, UploadFile, HTTPException

from ...db.store import add_document, get_document, next_id, update_status
from ...models.schemas import DocumentOut, AIProbabilityResult
from ...services.text_extraction import extract_text, word_count
from ...services.ai_analysis import analyze_ai_probability

router = APIRouter(prefix="/api/v1", tags=["documents"])


@router.post("/documents", response_model=DocumentOut)
async def upload_document(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Dosya adı eksik")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Dosya boş")
    try:
        text = extract_text(file.filename, data)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Metin çıkarılamadı: {e}")
    if not text.strip():
        raise HTTPException(status_code=422, detail="Dosyadan metin çıkarılamadı (boş veya taranmış PDF olabilir)")

    doc_id = next_id()
    rec = {
        "id": doc_id,
        "title": file.filename.rsplit(".", 1)[0],
        "author": None,
        "file_name": file.filename,
        "content_text": text,
        "word_count": word_count(text),
        "status": "işleniyor",
    }
    add_document(rec)
    return DocumentOut(
        id=doc_id, title=rec["title"], author=rec["author"],
        file_name=rec["file_name"], word_count=rec["word_count"], status=rec["status"],
    )


@router.get("/documents/{doc_id}", response_model=DocumentOut)
async def get_document_route(doc_id: str):
    rec = get_document(doc_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Belge bulunamadı")
    return DocumentOut(
        id=rec["id"], title=rec["title"], author=rec["author"],
        file_name=rec["file_name"], word_count=rec["word_count"], status=rec["status"],
    )


@router.post("/analysis/ai-probability/{doc_id}", response_model=AIProbabilityResult)
async def ai_probability_for(doc_id: str):
    rec = get_document(doc_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Belge bulunamadı")
    result = await analyze_ai_probability(rec["content_text"])
    update_status(doc_id, "analiz edildi")
    return result
