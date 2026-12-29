from pydantic import BaseModel, Field
from typing import Any, Optional


class DocumentOut(BaseModel):
    id: str
    title: str
    author: Optional[str] = None
    file_name: str
    word_count: int
    status: str


class AnalysisOut(BaseModel):
    document_id: str
    tipo: str
    result: dict[str, Any]


class AIProbabilityResult(BaseModel):
    probability: float = Field(ge=0.0, le=1.0, description="AI kullanım risk göstergesi (%)")
    risk_level: str  # "düşük" | "orta" | "yüksek"
    indicators: dict[str, Any]
    explanation: str
    note: str = "Bu bir risk göstergesidir; kesin tespit değildir."


class HealthOut(BaseModel):
    status: str
    llm_configured: bool


class ReferenceOut(BaseModel):
    raw: str
    author: Optional[str] = None
    year: Optional[str] = None


class InTextCitationOut(BaseModel):
    raw: str
    author: Optional[str] = None
    year: Optional[str] = None


class ReferencesResult(BaseModel):
    section_found: bool
    section_source: str = "başlık"
    style: str
    reference_count: int
    in_text_citation_count: int
    references: list[ReferenceOut]
    in_text_citations: list[InTextCitationOut]
    matched_count: int
    in_text_without_bibliography: list[str]
    bibliography_without_text: list[str]
    notes: list[str]


class AuditCheck(BaseModel):
    id: str
    category: str
    title: str
    passed: bool
    severity: str
    message: str
    detail: Any = None


class AuditResult(BaseModel):
    compliance_score: float
    passed_count: int
    failed_count: int
    checks: list[AuditCheck]
    headings: list[str]
    profile: dict[str, Any]
    notes: list[str]


class DOICheck(BaseModel):
    doi: str
    exists: bool
    status_code: Optional[int] = None


class URLCheck(BaseModel):
    url: str
    exists: bool
    status_code: Optional[int] = None


class SuspiciousClaim(BaseModel):
    claim: str = ""
    reason: str = ""


class ValidationResult(BaseModel):
    verification_score: float
    passed_count: int
    failed_count: int
    checks: list[dict[str, Any]]
    doi_checks: list[DOICheck]
    url_checks: list[URLCheck]
    numeric_claims: list[str]
    absolute_claims: list[str]
    suspicious_claims: list[SuspiciousClaim]
    llm_used: bool
    llm_error: Optional[str] = None
    reference_count: int
    in_text_citation_count: int
    matched_count: int
    in_text_without_bibliography: list[str]
    bibliography_without_text: list[str]
    notes: list[str]


class DOICheck(BaseModel):
    doi: str
    exists: bool
    status_code: Optional[int] = None


class URLCheck(BaseModel):
    url: str
    exists: bool
    status_code: Optional[int] = None


class SuspiciousClaim(BaseModel):
    claim: str = ""
    reason: str = ""


class ValidationResult(BaseModel):
    verification_score: float
    passed_count: int
    failed_count: int
    checks: list[dict[str, Any]]
    doi_checks: list[DOICheck]
    url_checks: list[URLCheck]
    numeric_claims: list[str]
    absolute_claims: list[str]
    suspicious_claims: list[SuspiciousClaim]
    llm_used: bool
    llm_error: Optional[str] = None
    reference_count: int
    in_text_citation_count: int
    matched_count: int
    in_text_without_bibliography: list[str]
    bibliography_without_text: list[str]
    notes: list[str]


class HarmonyDimension(BaseModel):
    key: str
    label: str
    score: float
    weight: float
    detail: str


class HarmonyResult(BaseModel):
    overall_score: float
    level: str
    dimensions: list[HarmonyDimension]
    word_count: int
    ai_heuristic_probability: float
    audit_compliance_score: float
    validation_verification_score: float
    matched_count: int
    reference_count: int
    in_text_citation_count: int
    notes: list[str]


class LiteraturePaper(BaseModel):
    title: str
    year: Optional[int] = None
    authors: list[str] = []
    doi: Optional[str] = None
    cited_by_count: int = 0
    semantic_scholar_citation_count: Optional[int] = None
    open_access: bool = False
    source: Optional[str] = None
    type: Optional[str] = None
    publisher: Optional[str] = None
    abstract: Optional[str] = None
    topics: list[str] = []
    url: Optional[str] = None
    openalex_url: Optional[str] = None


class LiteratureResult(BaseModel):
    query: str
    papers: list[LiteraturePaper]
    insights: dict[str, Any]
