from fastapi import APIRouter, HTTPException, Request

from ...db.store import get_document
from ...models.schemas import HarmonyResult
from ...services.harmony import analyze_harmony

router = APIRouter(prefix="/api/v1", tags=["harmony"])


@router.post("/harmony/{doc_id}", response_model=HarmonyResult)
async def harmony_document(doc_id: str, request: Request):
    rec = get_document(doc_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Belge bulunamadı")
    profile = None
    try:
        if request.headers.get("content-length"):
            profile = await request.json()
    except Exception:
        profile = None
    result = await analyze_harmony(rec["content_text"], profile)
    return HarmonyResult(**result)
