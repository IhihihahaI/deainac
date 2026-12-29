from fastapi import APIRouter, HTTPException, Request

from ...db.store import get_document
from ...models.schemas import AuditResult
from ...services.audit import analyze_audit

router = APIRouter(prefix="/api/v1", tags=["audit"])


@router.post("/audit/{doc_id}", response_model=AuditResult)
async def audit_document(doc_id: str, request: Request):
    rec = get_document(doc_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Belge bulunamadı")
    profile = None
    try:
        if request.headers.get("content-length"):
            profile = await request.json()
    except Exception:
        profile = None
    result = analyze_audit(rec["content_text"], profile)
    return AuditResult(**result)
