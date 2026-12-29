from fastapi import APIRouter, HTTPException

from ...db.store import get_document
from ...models.schemas import ReferencesResult
from ...services.bibliography import analyze_references

router = APIRouter(prefix="/api/v1", tags=["references"])


@router.post("/references/analyze/{doc_id}", response_model=ReferencesResult)
async def analyze(doc_id: str):
    rec = get_document(doc_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Belge bulunamadı")
    result = analyze_references(rec["content_text"])
    return ReferencesResult(**result)
