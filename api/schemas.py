# api/schemas.py

# FastAPI ke liye request/response Pydantic models
# PHP backend in models ke hisaab se request bhejega
# Agents/schemas.py se alag — yeh sirf API layer ke liye hai

from pydantic import BaseModel, Field
from typing import Any


# ── Chat Endpoint ──────────────────────────────────────────────────────────

class APIChatRequest(BaseModel):
    """PHP se aane wali chat request"""
    query: str = Field(..., min_length=1, max_length=2000)
    tenant_id: str = Field(...)
    user_id: str = Field(...)
    level: str = Field(default="mid")       # low / mid / high
    session_id: str | None = Field(default=None)


class APIChatResponse(BaseModel):
    """PHP ko jaane wala chat response"""
    success: bool
    intent: str
    module: str
    agent_used: str
    actions: list[str]
    data_required: list[str]
    execution_plan: list[str]
    final_output: str
    confidence_score: float
    metadata: dict[str, Any] = {}
    error: str | None = None


# ── Document Processing Endpoint ───────────────────────────────────────────

class APIDocumentResponse(BaseModel):
    """Document processing ka response"""
    success: bool
    form_name: str | None = None
    form_id: str | None = None
    filled_form: dict[str, Any] = {}
    confidence: dict[str, float] = {}
    conflicts: list[dict] = []
    missing: list[dict] = []
    documents_processed: int = 0
    overall_confidence: float = 0.0
    summary: dict[str, Any] = {}
    doc_id: str | None = None
    error: str | None = None


# ── Health Check ───────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    """Server health check"""
    status: str
    app_name: str
    version: str = "1.0.0"