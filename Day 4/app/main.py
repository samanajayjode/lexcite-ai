"""FastAPI application entrypoint and routes for LexCite AI."""

from __future__ import annotations

from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path as FsPath
import secrets
from urllib.parse import urlencode
from uuid import uuid4

from fastapi import Depends, FastAPI, File, Form, HTTPException, Path as ApiPath, Query, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.database import SessionLocal, engine as default_engine, get_db, get_session, init_db
from app.models import Document, Section, User
from app.services.answer_service import AnswerService
from app.services.auth_service import (
    AuthRedirectException,
    AuthService,
    create_signed_session_token,
    generate_csrf_token,
    require_page_session,
    require_session_or_401,
    sanitize_next_path,
    should_use_secure_cookie,
    verify_csrf_token,
)
from app.services.document_service import DocumentService
from app.services.evaluation_service import EvaluationAlreadyRunningError, EvaluationService
from app.services.library_service import LibraryService
from app.services.section_service import SectionService
from app.services.thread_service import DuplicatePinError, ThreadService
from app.services.upload_security import UploadValidationError, save_validated_pdf_upload


APP_DIR = FsPath(__file__).resolve().parent
templates = Jinja2Templates(directory=str(APP_DIR / "templates"))

_document_service = DocumentService()
_section_service = SectionService()
_library_service = LibraryService(document_service=_document_service, section_service=_section_service)
_answer_service = AnswerService(section_service=_section_service)
_thread_service = ThreadService()
_evaluation_service = EvaluationService()
_auth_service = AuthService()
_processed_submission_ids: deque[str] = deque(maxlen=500)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite tables, Day 3/4 schema extensions, optional env admin bootstrap, and stale run cleanup."""
    init_db()
    with get_session() as startup_db:
        _auth_service.bootstrap_admin_from_env(startup_db)
        _evaluation_service.mark_stale_runs_interrupted(startup_db)
    yield


app = FastAPI(
    title=settings.app_name,
    description="Cited Legal Research Assistant for Indian IT and Data Protection Law.",
    version="0.4.0",
    debug=settings.debug,
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")


@app.exception_handler(AuthRedirectException)
async def auth_redirect_handler(_request: Request, exc: AuthRedirectException) -> RedirectResponse:
    """Redirect unauthenticated HTML browser requests cleanly to /login."""
    return RedirectResponse(url=exc.location, status_code=303)


@app.middleware("http")
async def add_security_headers(request: Request, call_next) -> Response:
    """Attach HTTP security headers and prevent caching of authenticated application pages."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "img-src 'self' data:; "
        "font-src 'self' https://cdn.jsdelivr.net; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'none'",
    )
    if not request.url.path.startswith("/static/"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


class AskRequest(BaseModel):
    """JSON payload for programmatic question answering."""

    question: str = Field(..., max_length=2000)
    thread_id: int | None = Field(default=None, ge=1)


class MatterCreateRequest(BaseModel):
    """JSON payload for creating a research matter thread."""

    name: str = Field(..., min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=1000)


class MatterAskRequest(BaseModel):
    """JSON payload for asking a question inside an existing matter."""

    question: str = Field(..., max_length=2000)


class PinSectionRequest(BaseModel):
    """JSON payload for pinning a corpus section to a research matter."""

    section_id: int = Field(..., ge=1)
    note: str | None = Field(default=None, max_length=1000)


def _require_html_auth(
    request: Request,
    db: Session = Depends(get_db),
) -> tuple[User, str]:
    return require_page_session(request, db)


def _require_api_auth(
    request: Request,
    db: Session = Depends(get_db),
) -> tuple[User, str]:
    return require_session_or_401(request, db)


def _verify_html_csrf(csrf_token: str, session_sid: str) -> None:
    if not verify_csrf_token(csrf_token, session_sid):
        raise HTTPException(status_code=403, detail="Invalid or missing CSRF token.")


def _verify_api_csrf(request: Request, session_sid: str) -> None:
    submitted = request.headers.get("x-csrf-token", "")
    if not verify_csrf_token(submitted, session_sid):
        raise HTTPException(status_code=403, detail="Invalid or missing X-CSRF-Token header.")


def _validate_clean_question(question: str) -> str:
    if "\x00" in question:
        raise HTTPException(status_code=400, detail="Question contains invalid control characters.")
    if len(question) > settings.max_question_length:
        raise HTTPException(
            status_code=400,
            detail=f"Question exceeds maximum allowed length of {settings.max_question_length} characters.",
        )
    return question


def _validate_search_query(query: str | None) -> str | None:
    if query is None:
        return None
    if "\x00" in query:
        raise HTTPException(status_code=400, detail="Search query contains invalid control characters.")
    if len(query) > settings.max_search_query_length:
        raise HTTPException(
            status_code=400,
            detail=f"Search query cannot exceed {settings.max_search_query_length} characters.",
        )
    return query


def _corpus_overview(db: Session) -> list[dict[str, object]]:
    """Build summary metadata and section counts for all imported documents."""
    docs = _document_service.list_documents(db)
    overview: list[dict[str, object]] = []
    for doc in docs:
        count = db.scalar(select(func.count(Section.id)).where(Section.document_id == doc.id)) or 0
        overview.append(
            {
                "id": doc.id,
                "title": doc.title,
                "document_type": doc.document_type,
                "authority": doc.authority,
                "publication_date": doc.publication_date,
                "version": doc.version,
                "processing_status": doc.processing_status,
                "section_count": count,
            }
        )
    return overview


def _answer_response_to_dict(result, thread_id: int | None = None) -> dict[str, object]:
    """Serialize AnswerResponse into the unified Day 2/3 JSON contract."""
    return {
        "question": result.question,
        "answered": result.answered,
        "status": result.status,
        "summary_text": result.summary_text,
        "key_points": result.key_points,
        "claims": [c.to_dict() for c in result.claims],
        "warnings": result.warnings,
        "citations": [c.to_dict() for c in result.citations],
        "closest_sections": [c.to_dict() for c in result.closest_sections],
        "evidence_note": result.evidence_note,
        "error_message": result.error_message,
        "answer_id": result.answer_id,
        "thread_id": thread_id,
    }


def _collect_source_sections(db: Session, result) -> list[dict[str, object]]:
    """Load verbatim DB source text entries matching verified AnswerResponse citations."""
    source_sections: list[dict[str, object]] = []
    for citation in result.citations:
        sec = _section_service.get_section_by_id(db, citation.section_id)
        if sec is not None:
            source_sections.append(
                {
                    "id": sec.id,
                    "document_id": sec.document_id,
                    "document_title": citation.document_title,
                    "document_type": citation.document_type,
                    "section_number": sec.section_number,
                    "heading": sec.heading,
                    "source_location": sec.source_location,
                    "full_text": sec.full_text,
                    "viewer_url": citation.viewer_url,
                }
            )
    return source_sections


@app.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, object]:
    """Return service health and imported corpus counts."""
    doc_count = db.scalar(select(func.count(Document.id))) or 0
    sec_count = db.scalar(select(func.count(Section.id))) or 0
    return {
        "status": "ok",
        "app": settings.app_name,
        "documents": doc_count,
        "sections": sec_count,
    }


@app.get("/login", response_class=HTMLResponse)
def login_page(
    request: Request,
    next: str | None = Query(default="/"),
    logged_out: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """Render the login screen with a pre-login CSRF cookie."""
    existing = _auth_service.resolve_session_user(request, db)
    safe_next = sanitize_next_path(next)
    if existing is not None:
        return RedirectResponse(url=safe_next, status_code=303)

    existing_nonce = request.cookies.get(settings.csrf_cookie_name)
    nonce = existing_nonce if existing_nonce and existing_nonce.isalnum() and len(existing_nonce) >= 16 else secrets.token_hex(16)
    csrf_token = generate_csrf_token(f"pre:{nonce}")
    resp = templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "app_name": settings.app_name,
            "current_user": None,
            "csrf_token": csrf_token,
            "next_url": safe_next,
            "entered_username": "",
            "error_message": None,
            "logged_out": logged_out == "1",
            "users_configured": _auth_service.count_users(db) > 0,
        },
    )
    resp.set_cookie(
        key=settings.csrf_cookie_name,
        value=nonce,
        httponly=True,
        samesite="lax",
        secure=should_use_secure_cookie(request),
        max_age=3600,
    )
    return resp


@app.post("/login")
def login_submit(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    next: str = Form("/"),
    csrf_token: str = Form(""),
    db: Session = Depends(get_db),
):
    """Authenticate credentials against scrypt hashes and issue a signed HttpOnly session cookie."""
    safe_next = sanitize_next_path(next)
    binding = _auth_service.resolve_csrf_binding(request)
    if not verify_csrf_token(csrf_token, binding):
        raise HTTPException(status_code=403, detail="Invalid or missing login CSRF token. Reload /login and try again.")

    clean_user = username.strip()[:64]
    if not clean_user or not password or "\x00" in clean_user or "\x00" in password or len(password) > 128:
        nonce = request.cookies.get(settings.csrf_cookie_name) or secrets.token_hex(16)
        resp = templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "app_name": settings.app_name,
                "current_user": None,
                "csrf_token": generate_csrf_token(f"pre:{nonce}"),
                "next_url": safe_next,
                "entered_username": clean_user,
                "error_message": "Username and password are required.",
                "logged_out": False,
                "users_configured": _auth_service.count_users(db) > 0,
            },
            status_code=400,
        )
        return resp

    user = _auth_service.authenticate_user(db, clean_user, password)
    if user is None:
        nonce = request.cookies.get(settings.csrf_cookie_name) or secrets.token_hex(16)
        resp = templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "app_name": settings.app_name,
                "current_user": None,
                "csrf_token": generate_csrf_token(f"pre:{nonce}"),
                "next_url": safe_next,
                "entered_username": clean_user,
                "error_message": "Invalid username or password.",
                "logged_out": False,
                "users_configured": _auth_service.count_users(db) > 0,
            },
            status_code=401,
        )
        return resp

    db.commit()
    token, _sid = create_signed_session_token(user)
    redirect = RedirectResponse(url=safe_next, status_code=303)
    redirect.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        httponly=True,
        samesite="lax",
        secure=should_use_secure_cookie(request),
        max_age=settings.session_max_age_seconds,
    )
    redirect.delete_cookie(key=settings.csrf_cookie_name)
    return redirect


@app.post("/logout")
def logout_submit(
    csrf_token: str = Form(""),
    auth: tuple[User, str] = Depends(_require_html_auth),
) -> RedirectResponse:
    """Clear active workspace session cookie cleanly after CSRF verification."""
    _user, sid = auth
    _verify_html_csrf(csrf_token, sid)
    redirect = RedirectResponse(url="/login?logged_out=1", status_code=303)
    redirect.delete_cookie(key=settings.session_cookie_name)
    return redirect


@app.get("/api/auth/me")
def get_current_user_api(auth: tuple[User, str] = Depends(_require_api_auth)) -> dict[str, object]:
    """Return profile metadata for the authenticated workspace user."""
    user, _sid = auth
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role,
    }


@app.get("/", response_class=HTMLResponse)
def index(
    request: Request,
    thread_id: int | None = Query(default=None, ge=1),
    auth: tuple[User, str] = Depends(_require_html_auth),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Render the main legal research dashboard in its empty state."""
    user, sid = auth
    corpus = _corpus_overview(db)
    matters = _thread_service.list_matters(db)
    selected_matter = _thread_service.get_matter(db, thread_id) if thread_id is not None else None
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.app_name,
            "current_user": user,
            "csrf_token": generate_csrf_token(sid),
            "corpus": corpus,
            "matters": matters,
            "selected_matter": selected_matter,
            "selected_thread_id": selected_matter["id"] if selected_matter else None,
            "question": "",
            "result": None,
            "source_sections": [],
        },
    )


@app.post("/ask", response_class=HTMLResponse)
def ask_question_form(
    request: Request,
    question: str = Form(""),
    thread_id: str | None = Form(default=None),
    csrf_token: str = Form(""),
    auth: tuple[User, str] = Depends(_require_html_auth),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Process a submitted legal question and render verified citations and source text."""
    user, sid = auth
    _verify_html_csrf(csrf_token, sid)
    _validate_clean_question(question)

    parsed_thread_id: int | None = None
    if thread_id is not None and thread_id.strip():
        try:
            parsed_thread_id = int(thread_id.strip())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid matter identifier.") from exc
        if parsed_thread_id < 1:
            raise HTTPException(status_code=400, detail="Invalid matter identifier.")

    corpus = _corpus_overview(db)
    matters = _thread_service.list_matters(db)
    if parsed_thread_id is not None:
        if _thread_service.get_matter(db, parsed_thread_id) is None:
            raise HTTPException(status_code=404, detail="Selected research matter not found.")

    result = _answer_service.answer_question(db, question=question, thread_id=parsed_thread_id, persist=True)
    db.commit()

    selected_matter = _thread_service.get_matter(db, parsed_thread_id) if parsed_thread_id is not None else None
    source_sections = _collect_source_sections(db, result)
    status_code = 200 if result.status != "invalid_input" else 400
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.app_name,
            "current_user": user,
            "csrf_token": generate_csrf_token(sid),
            "corpus": corpus,
            "matters": matters,
            "selected_matter": selected_matter,
            "selected_thread_id": selected_matter["id"] if selected_matter else None,
            "question": question,
            "result": result,
            "source_sections": source_sections,
        },
        status_code=status_code,
    )


@app.post("/api/ask")
def ask_question_api(
    request: Request,
    payload: AskRequest,
    auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> JSONResponse:
    """JSON endpoint returning extractive answer and verified database citations."""
    _user, sid = auth
    _verify_api_csrf(request, sid)
    _validate_clean_question(payload.question)

    if payload.thread_id is not None and _thread_service.get_matter(db, payload.thread_id) is None:
        raise HTTPException(status_code=404, detail="Research matter not found.")

    result = _answer_service.answer_question(
        db,
        question=payload.question,
        thread_id=payload.thread_id,
        persist=True,
    )
    db.commit()
    status_code = 200 if result.status != "invalid_input" else 400
    return JSONResponse(
        status_code=status_code,
        content=_answer_response_to_dict(result, thread_id=payload.thread_id),
    )


@app.get("/library", response_class=HTMLResponse)
def library_browser(
    request: Request,
    q: str | None = Query(default=None),
    document_id: int | None = Query(default=None, ge=1),
    section_id: int | None = Query(default=None, ge=1),
    auth: tuple[User, str] = Depends(_require_html_auth),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Render the interactive Legal Library Browser with expandable document/section tree."""
    user, sid = auth
    clean_q = _validate_search_query(q)
    corpus = _corpus_overview(db)
    matters = _thread_service.list_matters(db)
    tree = _library_service.get_library_tree(db, query=clean_q, document_id=document_id)

    initial_section = None
    if section_id is not None:
        initial_section = _library_service.get_section_detail(db, section_id)
    elif tree["documents"]:
        first_doc = tree["documents"][0]
        if first_doc["sections"]:
            initial_section = _library_service.get_section_detail(db, first_doc["sections"][0]["id"])

    return templates.TemplateResponse(
        request=request,
        name="library.html",
        context={
            "app_name": settings.app_name,
            "current_user": user,
            "csrf_token": generate_csrf_token(sid),
            "corpus": corpus,
            "matters": matters,
            "library_tree": tree,
            "initial_query": tree["query"],
            "initial_document_id": document_id,
            "initial_section": initial_section,
        },
    )


@app.get("/api/library")
def get_library_api(
    q: str | None = Query(default=None),
    document_id: int | None = Query(default=None, ge=1),
    _auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return documents and filtered section tree from the stored SQLite corpus."""
    clean_q = _validate_search_query(q)
    return _library_service.get_library_tree(db, query=clean_q, document_id=document_id)


@app.post("/api/documents/upload")
async def upload_corpus_document_api(
    request: Request,
    file: UploadFile = File(...),
    title: str = Form(""),
    document_type: str = Form("Notification"),
    authority: str = Form("MeitY / Gazette of India"),
    source_url: str = Form(""),
    publication_date: str = Form(""),
    version: str = Form(""),
    auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> JSONResponse:
    """Validate and safely store/ingest an administrator-uploaded statutory PDF document."""
    user, sid = auth
    _verify_api_csrf(request, sid)
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator role is required to upload corpus documents.")

    clean_title = " ".join(title.split()).strip()[:512]
    if not clean_title or len(clean_title) < 3:
        raise HTTPException(status_code=400, detail="Document title is required (minimum 3 characters).")
    if "\x00" in clean_title or "\x00" in document_type or "\x00" in authority:
        raise HTTPException(status_code=400, detail="Metadata contains invalid control characters.")

    allowed_doc_types = {"Act", "Rules", "Notification", "Corrigendum", "Amendment", "Order"}
    clean_doc_type = document_type.strip()
    if clean_doc_type not in allowed_doc_types:
        raise HTTPException(
            status_code=400,
            detail=f"document_type must be one of: {', '.join(sorted(allowed_doc_types))}.",
        )

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    raw_bytes = await file.read(max_bytes + 1)
    try:
        saved = save_validated_pdf_upload(
            raw_filename=file.filename,
            payload=raw_bytes,
            target_dir=settings.raw_data_dir,
            max_size_bytes=max_bytes,
        )
    except UploadValidationError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    clean_source_url = source_url.strip()[:1024]
    if clean_source_url and not clean_source_url.lower().startswith(("https://", "http://")):
        raise HTTPException(status_code=400, detail="source_url must start with https:// or http://.")

    document, parse_result, created_new = _document_service.ingest_file(
        db=db,
        file_path=saved.saved_path,
        title=clean_title,
        document_type=clean_doc_type,
        source_url=clean_source_url or f"local://{saved.sanitized_filename}",
        authority=" ".join(authority.split()).strip()[:256] or "Authorized Upload",
        publication_date=publication_date.strip()[:64] or None,
        version=version.strip()[:256] or None,
        strategy="auto",
    )
    db.commit()
    return JSONResponse(
        status_code=201,
        content={
            "document_id": document.id,
            "title": document.title,
            "document_type": document.document_type,
            "filename": saved.sanitized_filename,
            "size_bytes": saved.size_bytes,
            "checksum": document.checksum,
            "processing_status": document.processing_status,
            "section_count": len(parse_result.sections),
            "created_new": created_new,
        },
    )


@app.get("/documents/{document_id}", response_class=HTMLResponse)
def view_document(
    request: Request,
    document_id: int = ApiPath(..., ge=1),
    section: str | None = Query(default=None, max_length=64),
    auth: tuple[User, str] = Depends(_require_html_auth),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Render an imported official document and its stored statutory sections."""
    user, sid = auth
    document = _document_service.get_document_by_id(db, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found in imported corpus.")

    sections = _section_service.get_sections_for_document(db, document_id)
    highlighted_number = _section_service.normalize_section_number(section) if section else None
    corpus = _corpus_overview(db)

    return templates.TemplateResponse(
        request=request,
        name="document_view.html",
        context={
            "app_name": settings.app_name,
            "current_user": user,
            "csrf_token": generate_csrf_token(sid),
            "corpus": corpus,
            "document": document,
            "sections": sections,
            "highlighted_number": highlighted_number,
        },
    )


@app.get("/api/sections/{section_id}")
def get_section_api(
    section_id: int = ApiPath(..., ge=1),
    _auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return exact stored statutory section text and provenance metadata."""
    detail = _library_service.get_section_detail(db, section_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Section not found in imported corpus.")
    return detail


@app.get("/matters", response_class=HTMLResponse)
def matters_list_page(
    request: Request,
    auth: tuple[User, str] = Depends(_require_html_auth),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Render saved research matters and the create-matter form."""
    user, sid = auth
    corpus = _corpus_overview(db)
    matters = _thread_service.list_matters(db)
    return templates.TemplateResponse(
        request=request,
        name="matters.html",
        context={
            "app_name": settings.app_name,
            "current_user": user,
            "csrf_token": generate_csrf_token(sid),
            "corpus": corpus,
            "matters": matters,
            "error_message": None,
        },
    )


@app.post("/matters")
def create_matter_form(
    request: Request,
    name: str = Form(""),
    description: str = Form(""),
    csrf_token: str = Form(""),
    auth: tuple[User, str] = Depends(_require_html_auth),
    db: Session = Depends(get_db),
):
    """Create a research matter from an HTML form and redirect to its workspace."""
    user, sid = auth
    _verify_html_csrf(csrf_token, sid)
    if "\x00" in name or "\x00" in description:
        raise HTTPException(status_code=400, detail="Matter inputs contain invalid control characters.")
    if len(name.strip()) > 160 or len(description.strip()) > 1000:
        raise HTTPException(status_code=400, detail="Matter name or description exceeds maximum allowed length.")

    try:
        matter = _thread_service.create_matter(db, name=name, description=description)
        db.commit()
    except ValueError as exc:
        corpus = _corpus_overview(db)
        matters = _thread_service.list_matters(db)
        return templates.TemplateResponse(
            request=request,
            name="matters.html",
            context={
                "app_name": settings.app_name,
                "current_user": user,
                "csrf_token": generate_csrf_token(sid),
                "corpus": corpus,
                "matters": matters,
                "error_message": str(exc),
            },
            status_code=400,
        )
    return RedirectResponse(url=f"/matters/{matter['id']}", status_code=303)


@app.get("/matters/{thread_id}", response_class=HTMLResponse)
def matter_detail_page(
    request: Request,
    thread_id: int = ApiPath(..., ge=1),
    error: str | None = Query(default=None, max_length=300),
    auth: tuple[User, str] = Depends(_require_html_auth),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Render a persistent research matter with Q&A history and pinned sections."""
    user, sid = auth
    matter = _thread_service.get_matter(db, thread_id)
    if matter is None:
        raise HTTPException(status_code=404, detail="Research matter not found.")
    corpus = _corpus_overview(db)
    return templates.TemplateResponse(
        request=request,
        name="matter_detail.html",
        context={
            "app_name": settings.app_name,
            "current_user": user,
            "csrf_token": generate_csrf_token(sid),
            "corpus": corpus,
            "matter": matter,
            "question": "",
            "latest_result": None,
            "form_error": error,
            "submission_id": uuid4().hex,
        },
    )


@app.post("/matters/{thread_id}/ask")
def ask_within_matter_form(
    thread_id: int = ApiPath(..., ge=1),
    question: str = Form(""),
    submission_id: str = Form(""),
    csrf_token: str = Form(""),
    auth: tuple[User, str] = Depends(_require_html_auth),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    """Submit a question within a matter thread using Post/Redirect/Get (303) and idempotency token."""
    _user, sid = auth
    _verify_html_csrf(csrf_token, sid)
    _validate_clean_question(question)

    clean_token = submission_id.strip()[:64]
    if clean_token:
        scoped_token = f"{thread_id}:{clean_token}"
        if scoped_token in _processed_submission_ids:
            return RedirectResponse(url=f"/matters/{thread_id}", status_code=303)
        _processed_submission_ids.append(scoped_token)

    try:
        result = _thread_service.ask_in_matter(
            db=db,
            answer_service=_answer_service,
            thread_id=thread_id,
            question=question,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    db.commit()
    if result.status == "invalid_input":
        query_str = urlencode({"error": result.error_message or "Question cannot be empty."})
        return RedirectResponse(url=f"/matters/{thread_id}?{query_str}", status_code=303)
    return RedirectResponse(url=f"/matters/{thread_id}", status_code=303)


@app.post("/matters/{thread_id}/delete")
def delete_matter_form(
    thread_id: int = ApiPath(..., ge=1),
    csrf_token: str = Form(""),
    auth: tuple[User, str] = Depends(_require_html_auth),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    """Delete a research matter from HTML UI confirmation and return to matters list."""
    _user, sid = auth
    _verify_html_csrf(csrf_token, sid)
    deleted = _thread_service.delete_matter(db, thread_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Research matter not found.")
    db.commit()
    return RedirectResponse(url="/matters", status_code=303)


@app.get("/matters/{thread_id}/note", response_class=HTMLResponse)
def printable_research_note_page(
    request: Request,
    thread_id: int = ApiPath(..., ge=1),
    auth: tuple[User, str] = Depends(_require_html_auth),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Render a clean, print-ready HTML Research Note for the given matter."""
    user, sid = auth
    note = _thread_service.build_research_note(db, thread_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Research matter not found.")
    return templates.TemplateResponse(
        request=request,
        name="research_note.html",
        context={
            "app_name": settings.app_name,
            "current_user": user,
            "csrf_token": generate_csrf_token(sid),
            "note": note,
        },
    )


@app.get("/api/threads")
def list_threads_api(
    _auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """List all saved research matters."""
    return {"matters": _thread_service.list_matters(db)}


@app.post("/api/threads")
def create_thread_api(
    request: Request,
    payload: MatterCreateRequest,
    auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> JSONResponse:
    """Create a new persistent research matter."""
    _user, sid = auth
    _verify_api_csrf(request, sid)
    if "\x00" in payload.name or (payload.description and "\x00" in payload.description):
        raise HTTPException(status_code=400, detail="Matter inputs contain invalid control characters.")
    try:
        matter = _thread_service.create_matter(
            db,
            name=payload.name,
            description=payload.description,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.commit()
    return JSONResponse(status_code=201, content=matter)


@app.get("/api/threads/{thread_id}")
def get_thread_api(
    thread_id: int = ApiPath(..., ge=1),
    _auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Retrieve a matter with its chronological Q&A history and pinned sections."""
    matter = _thread_service.get_matter(db, thread_id)
    if matter is None:
        raise HTTPException(status_code=404, detail="Research matter not found.")
    return matter


@app.delete("/api/threads/{thread_id}")
def delete_thread_api(
    request: Request,
    thread_id: int = ApiPath(..., ge=1),
    auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Delete a saved research matter and its child history/pins."""
    _user, sid = auth
    _verify_api_csrf(request, sid)
    deleted = _thread_service.delete_matter(db, thread_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Research matter not found.")
    db.commit()
    return {"deleted": True, "thread_id": thread_id}


@app.post("/api/threads/{thread_id}/ask")
def ask_in_thread_api(
    request: Request,
    payload: MatterAskRequest,
    thread_id: int = ApiPath(..., ge=1),
    auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> JSONResponse:
    """Ask a question within a matter thread, grounding and preserving citations."""
    _user, sid = auth
    _verify_api_csrf(request, sid)
    _validate_clean_question(payload.question)
    try:
        result = _thread_service.ask_in_matter(
            db=db,
            answer_service=_answer_service,
            thread_id=thread_id,
            question=payload.question,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    db.commit()
    status_code = 200 if result.status != "invalid_input" else 400
    return JSONResponse(
        status_code=status_code,
        content=_answer_response_to_dict(result, thread_id=thread_id),
    )


@app.post("/api/threads/{thread_id}/pins")
def pin_section_api(
    request: Request,
    payload: PinSectionRequest,
    thread_id: int = ApiPath(..., ge=1),
    auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> JSONResponse:
    """Pin an existing corpus section to a research matter (preventing duplicates)."""
    _user, sid = auth
    _verify_api_csrf(request, sid)
    try:
        pin = _thread_service.pin_section(
            db=db,
            thread_id=thread_id,
            section_id=payload.section_id,
            note=payload.note,
        )
    except DuplicatePinError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    db.commit()
    return JSONResponse(status_code=201, content=pin)


@app.delete("/api/threads/{thread_id}/pins/{section_id}")
def unpin_section_api(
    request: Request,
    thread_id: int = ApiPath(..., ge=1),
    section_id: int = ApiPath(..., ge=1),
    auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Unpin a section from a research matter."""
    _user, sid = auth
    _verify_api_csrf(request, sid)
    try:
        removed = _thread_service.unpin_section(db=db, thread_id=thread_id, section_id=section_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if not removed:
        raise HTTPException(status_code=404, detail="Pinned section not found in this matter.")
    db.commit()
    return {"unpinned": True, "thread_id": thread_id, "section_id": section_id}


@app.get("/api/threads/{thread_id}/note")
def get_research_note_api(
    thread_id: int = ApiPath(..., ge=1),
    _auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return structured JSON payload for a printable matter research note."""
    note = _thread_service.build_research_note(db, thread_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Research matter not found.")
    return note


def _resolve_eval_session_factory(db: Session) -> sessionmaker[Session]:
    """Use the active dependency-injected engine (e.g. isolated test DB) or production SessionLocal."""
    bind = db.get_bind()
    if bind is default_engine:
        return SessionLocal
    return sessionmaker(bind=bind, autoflush=False, autocommit=False, expire_on_commit=False)


@app.get("/evaluation", response_class=HTMLResponse)
def evaluation_dashboard_page(
    request: Request,
    run_id: int | None = Query(default=None, ge=1),
    auth: tuple[User, str] = Depends(_require_html_auth),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Render the Evaluation Dashboard without auto-triggering a benchmark execution."""
    user, sid = auth
    status_payload = _evaluation_service.get_status_payload(db, run_id=run_id)
    return templates.TemplateResponse(
        request=request,
        name="evaluation.html",
        context={
            "app_name": settings.app_name,
            "current_user": user,
            "csrf_token": generate_csrf_token(sid),
            "corpus": _corpus_overview(db),
            "eval_state": status_payload,
        },
    )


@app.post("/api/evaluation/run")
def start_evaluation_run_api(
    request: Request,
    auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> JSONResponse:
    """Start the 40-question evaluation benchmark in the background (409 if already running)."""
    _user, sid = auth
    _verify_api_csrf(request, sid)
    factory = _resolve_eval_session_factory(db)
    try:
        started = _evaluation_service.start_background_run(
            session_factory=factory,
            answer_service=_answer_service,
        )
    except EvaluationAlreadyRunningError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return JSONResponse(status_code=202, content=started)


@app.get("/api/evaluation/status")
def evaluation_status_api(
    run_id: int | None = Query(default=None, ge=1),
    _auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return current evaluation execution progress, metrics, and saved run list."""
    return _evaluation_service.get_status_payload(db, run_id=run_id)


@app.get("/api/evaluation/runs")
def list_evaluation_runs_api(
    _auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """List persisted evaluation runs newest first."""
    return {"runs": _evaluation_service.list_runs(db)}


@app.get("/api/evaluation/runs/{run_id}")
def get_evaluation_run_api(
    run_id: int = ApiPath(..., ge=1),
    _auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Fetch complete metrics and per-question outcomes for a persisted evaluation run."""
    detail = _evaluation_service.get_run_detail(db, run_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Evaluation run not found.")
    return detail


def _build_export_response(db: Session, run_id: int, format_name: str) -> Response:
    fmt = format_name.strip().lower()
    if fmt == "json":
        payload = _evaluation_service.export_run_json(db, run_id)
        if payload is None:
            raise HTTPException(status_code=404, detail="Evaluation run not found.")
        return Response(
            content=payload,
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="lexcite_eval_run_{run_id}.json"'},
        )
    if fmt == "csv":
        payload = _evaluation_service.export_run_csv(db, run_id)
        if payload is None:
            raise HTTPException(status_code=404, detail="Evaluation run not found.")
        return Response(
            content=payload,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="lexcite_eval_run_{run_id}.csv"'},
        )
    raise HTTPException(status_code=400, detail="Unsupported export format. Use 'json' or 'csv'.")


@app.get("/api/evaluation/runs/{run_id}/export")
def export_evaluation_run_api(
    run_id: int = ApiPath(..., ge=1),
    format: str = Query(default="json", max_length=16),
    _auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> Response:
    """Export a persisted evaluation run as downloadable JSON or CSV."""
    return _build_export_response(db, run_id, format)


@app.get("/api/evaluation/export")
def export_latest_evaluation_api(
    run_id: int | None = Query(default=None, ge=1),
    format: str = Query(default="json", max_length=16),
    _auth: tuple[User, str] = Depends(_require_api_auth),
    db: Session = Depends(get_db),
) -> Response:
    """Export either the specified run or latest persisted evaluation run as JSON or CSV."""
    target_id = run_id
    if target_id is None:
        latest = _evaluation_service.get_latest_run(db)
        if latest is None:
            raise HTTPException(status_code=404, detail="No evaluation runs available to export.")
        target_id = int(latest["run_id"])
    return _build_export_response(db, target_id, format)
