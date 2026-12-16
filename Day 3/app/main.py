"""FastAPI application entrypoint and routes for LexCite AI."""

from __future__ import annotations

from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlencode
from uuid import uuid4

from fastapi import Depends, FastAPI, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db, init_db
from app.models import Document, Section
from app.services.answer_service import AnswerService
from app.services.document_service import DocumentService
from app.services.library_service import LibraryService
from app.services.section_service import SectionService
from app.services.thread_service import DuplicatePinError, ThreadService


APP_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(APP_DIR / "templates"))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite tables and Day 3 schema extensions on startup."""
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    description="Cited Legal Research Assistant for Indian IT and Data Protection Law.",
    version="0.3.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")

_document_service = DocumentService()
_section_service = SectionService()
_library_service = LibraryService(document_service=_document_service, section_service=_section_service)
_answer_service = AnswerService(section_service=_section_service)
_thread_service = ThreadService()
_processed_submission_ids: deque[str] = deque(maxlen=500)


class AskRequest(BaseModel):
    """JSON payload for programmatic question answering."""

    question: str
    thread_id: int | None = None


class MatterCreateRequest(BaseModel):
    """JSON payload for creating a research matter thread."""

    name: str
    description: str | None = None


class MatterAskRequest(BaseModel):
    """JSON payload for asking a question inside an existing matter."""

    question: str


class PinSectionRequest(BaseModel):
    """JSON payload for pinning a corpus section to a research matter."""

    section_id: int
    note: str | None = None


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


@app.get("/", response_class=HTMLResponse)
def index(
    request: Request,
    thread_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Render the main legal research dashboard in its empty state."""
    corpus = _corpus_overview(db)
    matters = _thread_service.list_matters(db)
    selected_matter = _thread_service.get_matter(db, thread_id) if thread_id is not None else None
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.app_name,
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
    thread_id: int | None = Form(default=None),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Process a submitted legal question and render verified citations and source text."""
    corpus = _corpus_overview(db)
    matters = _thread_service.list_matters(db)
    if thread_id is not None:
        if _thread_service.get_matter(db, thread_id) is None:
            raise HTTPException(status_code=404, detail="Selected research matter not found.")

    result = _answer_service.answer_question(db, question=question, thread_id=thread_id, persist=True)
    db.commit()

    selected_matter = _thread_service.get_matter(db, thread_id) if thread_id is not None else None
    source_sections = _collect_source_sections(db, result)
    status_code = 200 if result.status != "invalid_input" else 400
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.app_name,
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
def ask_question_api(payload: AskRequest, db: Session = Depends(get_db)) -> JSONResponse:
    """JSON endpoint returning extractive answer and verified database citations."""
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
    document_id: int | None = Query(default=None),
    section_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Render the interactive Legal Library Browser with expandable document/section tree."""
    corpus = _corpus_overview(db)
    matters = _thread_service.list_matters(db)
    tree = _library_service.get_library_tree(db, query=q, document_id=document_id)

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
    document_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return documents and filtered section tree from the stored SQLite corpus."""
    return _library_service.get_library_tree(db, query=q, document_id=document_id)


@app.get("/documents/{document_id}", response_class=HTMLResponse)
def view_document(
    request: Request,
    document_id: int,
    section: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Render an imported official document and its stored statutory sections."""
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
            "corpus": corpus,
            "document": document,
            "sections": sections,
            "highlighted_number": highlighted_number,
        },
    )


@app.get("/api/sections/{section_id}")
def get_section_api(section_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    """Return exact stored statutory section text and provenance metadata."""
    detail = _library_service.get_section_detail(db, section_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Section not found in imported corpus.")
    return detail


@app.get("/matters", response_class=HTMLResponse)
def matters_list_page(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    """Render saved research matters and the create-matter form."""
    corpus = _corpus_overview(db)
    matters = _thread_service.list_matters(db)
    return templates.TemplateResponse(
        request=request,
        name="matters.html",
        context={
            "app_name": settings.app_name,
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
    db: Session = Depends(get_db),
):
    """Create a research matter from an HTML form and redirect to its workspace."""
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
    thread_id: int,
    error: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Render a persistent research matter with Q&A history and pinned sections."""
    matter = _thread_service.get_matter(db, thread_id)
    if matter is None:
        raise HTTPException(status_code=404, detail="Research matter not found.")
    corpus = _corpus_overview(db)
    return templates.TemplateResponse(
        request=request,
        name="matter_detail.html",
        context={
            "app_name": settings.app_name,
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
    thread_id: int,
    question: str = Form(""),
    submission_id: str = Form(""),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    """Submit a question within a matter thread using Post/Redirect/Get (303) and idempotency token."""
    clean_token = submission_id.strip()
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
def delete_matter_form(thread_id: int, db: Session = Depends(get_db)) -> RedirectResponse:
    """Delete a research matter from HTML UI confirmation and return to matters list."""
    deleted = _thread_service.delete_matter(db, thread_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Research matter not found.")
    db.commit()
    return RedirectResponse(url="/matters", status_code=303)


@app.get("/matters/{thread_id}/note", response_class=HTMLResponse)
def printable_research_note_page(
    request: Request,
    thread_id: int,
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Render a clean, print-ready HTML Research Note for the given matter."""
    note = _thread_service.build_research_note(db, thread_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Research matter not found.")
    return templates.TemplateResponse(
        request=request,
        name="research_note.html",
        context={
            "app_name": settings.app_name,
            "note": note,
        },
    )


@app.get("/api/threads")
def list_threads_api(db: Session = Depends(get_db)) -> dict[str, object]:
    """List all saved research matters."""
    return {"matters": _thread_service.list_matters(db)}


@app.post("/api/threads")
def create_thread_api(payload: MatterCreateRequest, db: Session = Depends(get_db)) -> JSONResponse:
    """Create a new persistent research matter."""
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
def get_thread_api(thread_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    """Retrieve a matter with its chronological Q&A history and pinned sections."""
    matter = _thread_service.get_matter(db, thread_id)
    if matter is None:
        raise HTTPException(status_code=404, detail="Research matter not found.")
    return matter


@app.delete("/api/threads/{thread_id}")
def delete_thread_api(thread_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    """Delete a saved research matter and its child history/pins."""
    deleted = _thread_service.delete_matter(db, thread_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Research matter not found.")
    db.commit()
    return {"deleted": True, "thread_id": thread_id}


@app.post("/api/threads/{thread_id}/ask")
def ask_in_thread_api(
    thread_id: int,
    payload: MatterAskRequest,
    db: Session = Depends(get_db),
) -> JSONResponse:
    """Ask a question within a matter thread, grounding and preserving citations."""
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
    thread_id: int,
    payload: PinSectionRequest,
    db: Session = Depends(get_db),
) -> JSONResponse:
    """Pin an existing corpus section to a research matter (preventing duplicates)."""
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
    thread_id: int,
    section_id: int,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Unpin a section from a research matter."""
    try:
        removed = _thread_service.unpin_section(db=db, thread_id=thread_id, section_id=section_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if not removed:
        raise HTTPException(status_code=404, detail="Pinned section not found in this matter.")
    db.commit()
    return {"unpinned": True, "thread_id": thread_id, "section_id": section_id}


@app.get("/api/threads/{thread_id}/note")
def get_research_note_api(thread_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    """Return structured JSON payload for a printable matter research note."""
    note = _thread_service.build_research_note(db, thread_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Research matter not found.")
    return note
