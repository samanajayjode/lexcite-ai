"""Research threads (matters), section pinning, and printable research note service."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.models import Answer, Document, PinnedSection, Section, Thread
from app.services.answer_service import AnswerResponse, AnswerService
from app.services.citation_service import CitationService


class DuplicatePinError(ValueError):
    """Raised when attempting to pin a section that is already pinned to the same matter."""


class ThreadService:
    """Manages persistent legal research matters, pinned sections, and print-ready notes."""

    @staticmethod
    def _safe_json_list(raw: str | None) -> list[object]:
        if not raw:
            return []
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return []
        return parsed if isinstance(parsed, list) else []

    @staticmethod
    def _format_iso(dt: datetime | None) -> str | None:
        if dt is None:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.isoformat()

    @staticmethod
    def _format_display_date(dt: datetime | None) -> str:
        if dt is None:
            return "Unknown date"
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.strftime("%d %B %Y, %H:%M UTC")

    def create_matter(
        self,
        db: Session,
        name: str,
        description: str | None = None,
    ) -> dict[str, object]:
        """Create and persist a new research matter thread."""
        clean_name = " ".join((name or "").split()).strip()
        if not clean_name:
            raise ValueError("Matter name cannot be empty.")

        clean_desc = (description or "").strip() or None
        now = datetime.now(timezone.utc)
        thread = Thread(
            title=clean_name,
            matter_name=clean_name,
            description=clean_desc,
            created_at=now,
            updated_at=now,
        )
        db.add(thread)
        db.flush()
        return self._serialize_matter_summary(thread, answer_count=0, pinned_count=0)

    def list_matters(self, db: Session) -> list[dict[str, object]]:
        """Return all saved matters ordered by most recently updated first."""
        threads = list(
            db.scalars(
                select(Thread).order_by(Thread.updated_at.desc(), Thread.id.desc())
            ).all()
        )
        if not threads:
            return []

        ans_counts = dict(
            db.execute(
                select(Answer.thread_id, func.count(Answer.id))
                .where(Answer.thread_id.is_not(None))
                .group_by(Answer.thread_id)
            ).all()
        )
        pin_counts = dict(
            db.execute(
                select(PinnedSection.thread_id, func.count(PinnedSection.id))
                .group_by(PinnedSection.thread_id)
            ).all()
        )
        return [
            self._serialize_matter_summary(
                thread,
                answer_count=int(ans_counts.get(thread.id, 0)),
                pinned_count=int(pin_counts.get(thread.id, 0)),
            )
            for thread in threads
        ]

    def get_matter(self, db: Session, thread_id: int) -> dict[str, object] | None:
        """Fetch one research matter with chronological Q&A history and pinned sections."""
        thread = db.get(Thread, thread_id)
        if thread is None:
            return None

        answers = list(
            db.scalars(
                select(Answer)
                .where(Answer.thread_id == thread_id)
                .order_by(Answer.created_at.asc(), Answer.id.asc())
            ).all()
        )
        pins = list(
            db.scalars(
                select(PinnedSection)
                .options(joinedload(PinnedSection.section).joinedload(Section.document))
                .where(PinnedSection.thread_id == thread_id)
                .order_by(PinnedSection.created_at.asc(), PinnedSection.id.asc())
            ).all()
        )

        serialized_answers = [self._serialize_answer(ans) for ans in answers]
        serialized_pins = [
            self._serialize_pin(pin)
            for pin in pins
            if pin.section is not None and pin.section.document is not None
        ]
        summary = self._serialize_matter_summary(
            thread,
            answer_count=len(serialized_answers),
            pinned_count=len(serialized_pins),
        )
        summary["answers"] = serialized_answers
        summary["pinned_sections"] = serialized_pins
        return summary

    def delete_matter(self, db: Session, thread_id: int) -> bool:
        """Delete a matter and its associated Q&A history and pinned sections."""
        thread = db.get(Thread, thread_id)
        if thread is None:
            return False
        db.delete(thread)
        db.flush()
        return True

    def ask_in_matter(
        self,
        db: Session,
        answer_service: AnswerService,
        thread_id: int,
        question: str,
    ) -> AnswerResponse:
        """Run the grounded QA pipeline and persist the result inside the given matter."""
        thread = db.get(Thread, thread_id)
        if thread is None:
            raise LookupError(f"Research matter {thread_id} was not found.")
        return answer_service.answer_question(
            db=db,
            question=question,
            thread_id=thread_id,
            persist=True,
        )

    def pin_section(
        self,
        db: Session,
        thread_id: int,
        section_id: int,
        note: str | None = None,
    ) -> dict[str, object]:
        """Pin an existing corpus section to a matter, rejecting duplicate pins."""
        thread = db.get(Thread, thread_id)
        if thread is None:
            raise LookupError(f"Research matter {thread_id} was not found.")

        section = db.scalar(
            select(Section)
            .options(joinedload(Section.document))
            .where(Section.id == section_id)
        )
        if section is None or section.document is None:
            raise LookupError(f"Section {section_id} does not exist in the imported corpus.")

        existing = db.scalar(
            select(PinnedSection).where(
                PinnedSection.thread_id == thread_id,
                PinnedSection.section_id == section_id,
            )
        )
        if existing is not None:
            unit = "Rule" if section.document.document_type == "Rules" else "Section"
            raise DuplicatePinError(
                f"{unit} {section.section_number} ({section.document.title}) is already pinned to this matter."
            )

        clean_note = (note or "").strip() or None
        pin = PinnedSection(
            thread_id=thread_id,
            section_id=section_id,
            note=clean_note,
            created_at=datetime.now(timezone.utc),
        )
        thread.updated_at = datetime.now(timezone.utc)
        db.add(pin)
        db.flush()
        db.refresh(pin)
        pin.section = section
        return self._serialize_pin(pin)

    def unpin_section(self, db: Session, thread_id: int, section_id: int) -> bool:
        """Remove a pinned section from a matter."""
        thread = db.get(Thread, thread_id)
        if thread is None:
            raise LookupError(f"Research matter {thread_id} was not found.")

        pin = db.scalar(
            select(PinnedSection).where(
                PinnedSection.thread_id == thread_id,
                PinnedSection.section_id == section_id,
            )
        )
        if pin is None:
            return False

        db.delete(pin)
        thread.updated_at = datetime.now(timezone.utc)
        db.flush()
        return True

    def build_research_note(self, db: Session, thread_id: int) -> dict[str, object] | None:
        """Assemble complete corpus-verified data for a printable matter research note."""
        matter = self.get_matter(db, thread_id)
        if matter is None:
            return None

        answers: list[dict[str, object]] = list(matter.get("answers", []))  # type: ignore[arg-type]

        # Collect referenced document and section records directly from SQLite so source details are authoritative.
        cited_section_ids: set[int] = set()
        for ans in answers:
            for cit in ans.get("citations", []):  # type: ignore[attr-defined]
                if isinstance(cit, dict) and isinstance(cit.get("section_id"), int):
                    cited_section_ids.add(cit["section_id"])
            for close in ans.get("closest_sections", []):  # type: ignore[attr-defined]
                if isinstance(close, dict) and isinstance(close.get("section_id"), int):
                    cited_section_ids.add(close["section_id"])

        section_map: dict[int, Section] = {}
        if cited_section_ids:
            loaded_sections = list(
                db.scalars(
                    select(Section)
                    .options(joinedload(Section.document))
                    .where(Section.id.in_(cited_section_ids))
                ).all()
            )
            section_map = {sec.id: sec for sec in loaded_sections}

        doc_sources: dict[int, dict[str, object]] = {}
        enriched_answers: list[dict[str, object]] = []
        for idx, ans in enumerate(answers, start=1):
            enriched_citations: list[dict[str, object]] = []
            for raw_cit in ans.get("citations", []):  # type: ignore[attr-defined]
                if not isinstance(raw_cit, dict):
                    continue
                cit_copy = dict(raw_cit)
                sec_obj = section_map.get(cit_copy.get("section_id", -1))
                if sec_obj is not None and sec_obj.document is not None:
                    doc = sec_obj.document
                    cit_copy.setdefault("authority", doc.authority)
                    cit_copy.setdefault("publication_date", doc.publication_date)
                    cit_copy.setdefault("source_url", doc.source_url)
                    cit_copy["full_text"] = sec_obj.full_text
                    doc_sources.setdefault(doc.id, self._serialize_doc_source(doc))
                enriched_citations.append(cit_copy)

            enriched_ans = dict(ans)
            enriched_ans["index"] = idx
            enriched_ans["citations"] = enriched_citations
            enriched_answers.append(enriched_ans)

        for pin in matter.get("pinned_sections", []):  # type: ignore[attr-defined]
            if isinstance(pin, dict) and isinstance(pin.get("document_id"), int):
                doc_id = pin["document_id"]
                if doc_id not in doc_sources:
                    doc_obj = db.get(Document, doc_id)
                    if doc_obj is not None:
                        doc_sources[doc_id] = self._serialize_doc_source(doc_obj)

        now = datetime.now(timezone.utc)
        return {
            "app_name": settings.app_name,
            "research_date": self._format_display_date(now),
            "generated_at": self._format_iso(now),
            "matter": {
                "id": matter["id"],
                "name": matter["name"],
                "description": matter["description"],
                "created_at": matter["created_at"],
                "created_at_display": matter["created_at_display"],
                "answer_count": matter["answer_count"],
                "pinned_count": matter["pinned_count"],
            },
            "questions_and_answers": enriched_answers,
            "pinned_sections": matter["pinned_sections"],
            "source_documents": [doc_sources[k] for k in sorted(doc_sources)],
        }

    def _serialize_matter_summary(
        self,
        thread: Thread,
        answer_count: int,
        pinned_count: int,
    ) -> dict[str, object]:
        name = thread.matter_name or thread.title
        return {
            "id": thread.id,
            "title": thread.title,
            "name": name,
            "matter_name": name,
            "description": thread.description,
            "created_at": self._format_iso(thread.created_at),
            "updated_at": self._format_iso(thread.updated_at or thread.created_at),
            "created_at_display": self._format_display_date(thread.created_at),
            "updated_at_display": self._format_display_date(thread.updated_at or thread.created_at),
            "answer_count": answer_count,
            "pinned_count": pinned_count,
            "url": f"/matters/{thread.id}",
            "note_url": f"/matters/{thread.id}/note",
        }

    def _serialize_answer(self, ans: Answer) -> dict[str, object]:
        citations = self._safe_json_list(ans.cited_sections)
        warnings = self._safe_json_list(ans.warnings_json)
        claims = self._safe_json_list(ans.claims_json)
        key_points = self._safe_json_list(ans.key_points_json)
        closest_sections = self._safe_json_list(ans.closest_sections_json)
        return {
            "id": ans.id,
            "thread_id": ans.thread_id,
            "question": ans.question,
            "answer_text": ans.answer_text,
            "answered": bool(ans.answered),
            "status": ans.status or ("answered" if ans.answered else "insufficient_evidence"),
            "citations": citations,
            "warnings": warnings,
            "claims": claims,
            "key_points": key_points,
            "closest_sections": closest_sections,
            "evidence_note": ans.evidence_note,
            "created_at": self._format_iso(ans.created_at),
            "created_at_display": self._format_display_date(ans.created_at),
        }

    def _serialize_pin(self, pin: PinnedSection) -> dict[str, object]:
        sec = pin.section
        doc = sec.document
        return {
            "pin_id": pin.id,
            "thread_id": pin.thread_id,
            "section_id": sec.id,
            "document_id": doc.id,
            "document_title": doc.title,
            "document_type": doc.document_type,
            "authority": doc.authority,
            "publication_date": doc.publication_date,
            "version": doc.version,
            "source_url": doc.source_url,
            "section_number": sec.section_number,
            "heading": sec.heading,
            "page_number": sec.page_number,
            "source_location": sec.source_location,
            "full_text": sec.full_text,
            "excerpt": CitationService._build_excerpt(sec.full_text),
            "viewer_url": f"/documents/{doc.id}#section-{sec.id}",
            "library_url": f"/library?document_id={doc.id}&section_id={sec.id}",
            "note": pin.note,
            "pinned_at": self._format_iso(pin.created_at),
            "pinned_at_display": self._format_display_date(pin.created_at),
        }

    @staticmethod
    def _serialize_doc_source(doc: Document) -> dict[str, object]:
        return {
            "id": doc.id,
            "title": doc.title,
            "document_type": doc.document_type,
            "authority": doc.authority,
            "publication_date": doc.publication_date,
            "version": doc.version,
            "source_url": doc.source_url,
            "checksum": doc.checksum,
        }
