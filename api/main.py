# api/main.py

# FastAPI server — PHP backend ko AI system expose karta hai
# Teen endpoints:
# GET  /health              → server check
# POST /chat                → agent pipeline
# POST /process-documents   → document auto form fill

import logging
import tempfile
import os
from contextlib import asynccontextmanager
from core.llm_router.providers import setup_providers 

from core.registry.setup import setup_registry

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from api.schemas import APIChatRequest, APIChatResponse, APIDocumentResponse, HealthResponse
from api.dashboard import router as dashboard_router
from api.llm_config import router as llm_config_router
from api.auth import verify_api_key
from agents.orchestrator import Orchestrator
from agents.schemas import ChatRequest, AgentLevel
from document_processor.form_filler import FormFiller
from config.settings import settings

# Logger setup
logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)


# ── In-memory chat session store ───────────────────────────────────────────
# Maps session_id → list of {role, content, timestamp}
_chat_sessions: dict[str, list[dict]] = {}

# ── In-memory document results store ──────────────────────────────────────
# Maps doc_id → processed document result (auto-saved after processing)
_saved_documents: dict[str, dict] = {}


# ── Lifespan — Server start/stop pe kya karna hai ─────────────────────────
# Orchestrator ek baar banao — har request pe nahi
# Kyunki Orchestrator mein sare 5 agents hain — baar baar banana slow hoga

orchestrator: Orchestrator | None = None
form_filler: FormFiller | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Server start hone pe
    global orchestrator, form_filler
    logger.info("[Server] Starting LegalMind AI...")
    setup_registry()  # Tool registry setup karo — sirf ek baar
    setup_providers() # LLM providers setup karo — sirf ek baar

    orchestrator = Orchestrator()
    form_filler = FormFiller()

    logger.info("[Server] Ready to serve requests!")
    yield

    # Server band hone pe
    logger.info("[Server] Shutting down...")


# ── FastAPI App ────────────────────────────────────────────────────────────
app = FastAPI(
    title="LegalMind AI",
    description="Multi-agent AI system for CA & Advocate SaaS",
    version="1.0.0",
    lifespan=lifespan
)

# CORS — PHP backend se requests allow karo
# Production mein sirf tumhara PHP domain daalo
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # Production mein change karo
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dashboard router register karo
app.include_router(dashboard_router)
app.include_router(llm_config_router)

# Static files serve karo — frontend ke liye
static_dir = Path("static")
if static_dir.exists():
    app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", include_in_schema=False)
async def serve_dashboard():
    """Root pe dashboard serve karo"""
    html_path = Path("static/index.html")
    if html_path.exists():
        return FileResponse(html_path)
    return {"message": "LegalMind AI is running. Visit /docs for API docs."}


# ── Endpoint 1: Health Check ───────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Server alive hai kya check karo.
    PHP deployment ke baad yeh call karo verify karne ke liye.
    Auth nahi chahiye — public endpoint.
    """
    return HealthResponse(
        status="ok",
        app_name=settings.app_name
    )


# ── Endpoint 2: Chat ───────────────────────────────────────────────────────

@app.post("/chat", response_model=APIChatResponse)
async def chat(
    request: APIChatRequest,
    api_key: str = Depends(verify_api_key)  # Auth check
):
    """
    Main chat endpoint — agent pipeline chalao.

    PHP se request aati hai:
    POST /chat
    Headers: X-API-Key: your-secret-key
    Body: {
        "query": "Show me active cases",
        "tenant_id": "TENANT-001",
        "user_id": "USER-001",
        "level": "mid"
    }
    """
    logger.info(
        f"[/chat] tenant: {request.tenant_id} | "
        f"query: '{request.query[:40]}...'"
    )

    try:
        # AgentLevel validate karo
        try:
            level = AgentLevel(request.level.lower())
        except ValueError:
            level = AgentLevel.MID  # Invalid level → default mid

        # ChatRequest banao — orchestrator ke liye
        chat_request = ChatRequest(
            query=request.query,
            tenant_id=request.tenant_id,
            user_id=request.user_id,
            level=level,
            session_id=request.session_id
        )

        # Orchestrator chalao — poora pipeline
        response = orchestrator.run(chat_request)

        # APIChatResponse banao — PHP ke liye
        return APIChatResponse(
            success=True,
            intent=response.intent,
            module=response.module.value,
            agent_used=response.agent_used.value,
            actions=response.actions,
            data_required=response.data_required,
            execution_plan=response.execution_plan,
            final_output=response.final_output,
            confidence_score=response.confidence_score,
            metadata=response.metadata
        )

    except Exception as e:
        logger.error(f"[/chat] Failed: {e}", exc_info=True)
        return APIChatResponse(
            success=False,
            intent=request.query,
            module="dashboard",
            agent_used="data",
            actions=[],
            data_required=[],
            execution_plan=[],
            final_output="Request process nahi ho saka. Please try again.",
            confidence_score=0.0,
            error=str(e)
        )


# ── Endpoint 3: Document Processing ───────────────────────────────────────

@app.post("/process-documents", response_model=APIDocumentResponse)
async def process_documents(
    files: list[UploadFile] = File(...),
    form_template: str = Form(default="client_form"),
    api_key: str = Depends(verify_api_key)  # Auth check
):
    """
    Documents upload karo — form auto fill ho jayegi.

    PHP se request aati hai:
    POST /process-documents
    Headers: X-API-Key: your-secret-key
    Form Data:
        files: [aadhar.jpg, pan.jpg]
        form_template: "client_form"

    Returns pre-filled form data with conflicts highlighted.
    """
    logger.info(
        f"[/process-documents] {len(files)} files | "
        f"template: {form_template}"
    )

    # Temp files save karo — process karne ke liye
    # Kyunki FastAPI UploadFile memory mein hoti hai
    # DocumentClassifier ko actual file path chahiye
    temp_paths = []

    try:
        for file in files:
            # File extension preserve karo — classifier ko chahiye
            suffix = os.path.splitext(file.filename)[1]

            # Temp file banao
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=suffix
            ) as tmp:
                content = await file.read()
                tmp.write(content)
                temp_paths.append(tmp.name)
                logger.debug(f"[/process-documents] Saved temp: {tmp.name}")

        # FormFiller chalao
        result = form_filler.process_documents(
            file_paths=temp_paths,
            form_template=form_template
        )

        if result.get("error"):
            return APIDocumentResponse(
                success=False,
                error=result["error"]
            )

        # Auto-save processed result
        import time as _time2
        doc_id = f"DOC-{_time2.strftime('%Y%m%d%H%M%S')}-{os.urandom(3).hex()}"
        _saved_documents[doc_id] = {
            "doc_id": doc_id,
            "saved_at": _time2.strftime("%Y-%m-%d %H:%M:%S"),
            "form_template": form_template,
            "files_processed": [f.filename for f in files],
            **result,
        }
        logger.info(f"[/process-documents] Auto-saved as {doc_id}")

        return APIDocumentResponse(
            success=True,
            form_name=result.get("form_name"),
            form_id=result.get("form_id"),
            filled_form=result.get("filled_form", {}),
            confidence=result.get("confidence", {}),
            conflicts=result.get("conflicts", []),
            missing=result.get("missing", []),
            documents_processed=result.get("documents_processed", 0),
            overall_confidence=result.get("overall_confidence", 0.0),
            summary=result.get("summary", {}),
            doc_id=doc_id
        )

    except Exception as e:
        logger.error(f"[/process-documents] Failed: {e}", exc_info=True)
        return APIDocumentResponse(
            success=False,
            error=str(e)
        )

    finally:
        # Temp files cleanup — hamesha delete karo
        # Sensitive documents hain — disk pe nahi rehne chahiye
        for path in temp_paths:
            try:
                os.unlink(path)
                logger.debug(f"[/process-documents] Cleaned temp: {path}")
            except Exception:
                pass


# ── Endpoint 4: Camera Capture Upload ──────────────────────────────────────

@app.post("/capture-document")
async def capture_document(
    file: UploadFile = File(...),
    api_key: str = Depends(verify_api_key)
):
    """
    Camera capture endpoint — single document classify + extract.
    Frontend sends captured image from camera or file picker.
    Returns classification and extracted data immediately.
    """
    logger.info(f"[/capture-document] File: {file.filename}")

    temp_path = None
    try:
        suffix = os.path.splitext(file.filename or "capture.jpg")[1] or ".jpg"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            temp_path = tmp.name

        result = form_filler.classifier.classify_and_extract(temp_path)

        # ── Auto-save camera captures (mirrors /process-documents behaviour) ──
        import time as _cam_time
        doc_id = f"CAM-{_cam_time.strftime('%Y%m%d%H%M%S')}-{os.urandom(3).hex()}"
        _saved_documents[doc_id] = {
            "doc_id":             doc_id,
            "saved_at":           _cam_time.strftime("%Y-%m-%d %H:%M:%S"),
            "form_template":      "camera_capture",
            "files_processed":    [file.filename or "camera_capture"],
            "source":             "camera",
            "extracted_fields":   result,
            "overall_confidence": result.get("confidence", {}).get("overall", 0)
                                  if isinstance(result.get("confidence"), dict)
                                  else result.get("confidence", 0),
        }
        logger.info(f"[/capture-document] Auto-saved as {doc_id}")

        return {
            "success": not bool(result.get("error")),
            "doc_id":  doc_id,
            **result,
        }

    except Exception as e:
        logger.error(f"[/capture-document] Failed: {e}", exc_info=True)
        return {"success": False, "error": str(e)}

    finally:
        if temp_path:
            try:
                os.unlink(temp_path)
            except Exception:
                pass


# ── Endpoint 5: Chat History ──────────────────────────────────────────────

@app.get("/chat-history/{session_id}")
async def get_chat_history(
    session_id: str,
    api_key: str = Depends(verify_api_key)
):
    """Get chat history for a session — reads from Redis (HotMemory)"""
    from core.memory import hot_memory
    history = hot_memory.get_history(session_id)
    return {"session_id": session_id, "messages": history, "count": len(history)}


# ── Endpoint 6: Saved Documents ───────────────────────────────────────────

@app.get("/saved-documents")
async def list_saved_documents(
    api_key: str = Depends(verify_api_key)
):
    """List all auto-saved document processing results"""
    return {
        "documents": list(_saved_documents.values()),
        "count": len(_saved_documents)
    }


@app.get("/saved-documents/{doc_id}")
async def get_saved_document(
    doc_id: str,
    api_key: str = Depends(verify_api_key)
):
    """Get a specific saved document result"""
    doc = _saved_documents.get(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@app.delete("/saved-documents/{doc_id}")
async def delete_saved_document(
    doc_id: str,
    api_key: str = Depends(verify_api_key)
):
    """Delete a saved document result"""
    if doc_id not in _saved_documents:
        raise HTTPException(status_code=404, detail="Document not found")
    del _saved_documents[doc_id]
    return {"success": True, "deleted": doc_id}