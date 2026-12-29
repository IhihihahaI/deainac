from fastapi import APIRouter, HTTPException, Request

from ...db.store import get_document
from ...models.schemas import ValidationResult
from ...services.validation import analyze_validation

router = APIRouter(prefix="/api/v1", tags=["validation"])


@router.post("/validation/{doc_id}", response_model=ValidationResult)
async def validate_document(doc_id: str, request: Request):
    rec = get_document(doc_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Belge bulunamadı")
    profile = None
    try:
        if request.headers.get("content-length"):
            profile = await request.json()
    except Exception:
        profile = None
    result = await analyze_validation(rec["content_text"], profile)
    return ValidationResult(**result)
