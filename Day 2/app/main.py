"""FastAPI application entrypoint and routes for LexCite AI."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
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
from app.services.section_service import SectionService


APP_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(APP_DIR / "templates"))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite tables on application startup."""
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    description="Cited Legal Research Assistant for Indian IT and Data Protection Law.",
    version="0.1.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")

_document_service = DocumentService()
_section_service = SectionService()
_answer_service = AnswerService(section_service=_section_service)


class AskRequest(BaseModel):
    """JSON payload for programmatic question answering."""

    question: str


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
def index(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    """Render the main legal research dashboard in its empty state."""
    corpus = _corpus_overview(db)
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.app_name,
            "corpus": corpus,
            "question": "",
            "result": None,
            "source_sections": [],
        },
    )


@app.post("/ask", response_class=HTMLResponse)
def ask_question_form(
    request: Request,
    question: str = Form(""),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Process a submitted legal question and render verified citations and source text."""
    corpus = _corpus_overview(db)
    result = _answer_service.answer_question(db, question=question, persist=True)
    db.commit()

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

    status_code = 200 if result.status != "invalid_input" else 400
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.app_name,
            "corpus": corpus,
            "question": question,
            "result": result,
            "source_sections": source_sections,
        },
        status_code=status_code,
    )


@app.post("/api/ask")
def ask_question_api(payload: AskRequest, db: Session = Depends(get_db)) -> JSONResponse:
    """JSON endpoint returning extractive answer and verified database citations."""
    result = _answer_service.answer_question(db, question=payload.question, persist=True)
    db.commit()
    status_code = 200 if result.status != "invalid_input" else 400
    return JSONResponse(
        status_code=status_code,
        content={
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
        },
    )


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
    sec = _section_service.get_section_by_id(db, section_id)
    if sec is None:
        raise HTTPException(status_code=404, detail="Section not found in imported corpus.")
    return {
        "id": sec.id,
        "document_id": sec.document_id,
        "document_title": sec.document.title,
        "section_number": sec.section_number,
        "heading": sec.heading,
        "full_text": sec.full_text,
        "page_number": sec.page_number,
        "source_location": sec.source_location,
    }
