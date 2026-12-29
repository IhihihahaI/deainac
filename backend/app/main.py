from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import get_settings
from .api.v1.documents import router as documents_router
from .api.v1.references import router as references_router
from .api.v1.audit import router as audit_router
from .api.v1.validation import router as validation_router
from .api.v1.literature import router as literature_router
from .api.v1.harmony import router as harmony_router
from .models.schemas import HealthOut

settings = get_settings()

app = FastAPI(
    title="Akademik AI Araştırma, Analiz ve Denetim Platformu",
    version="0.1.0",
    description="Akademik araştırma, analiz ve denetim motoru (v1)",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents_router)
app.include_router(references_router)
app.include_router(audit_router)
app.include_router(validation_router)
app.include_router(literature_router)
app.include_router(harmony_router)


@app.get("/api/v1/health", response_model=HealthOut)
async def health():
    return HealthOut(status="ok", llm_configured=bool(settings.llm_base_url and settings.llm_model))
