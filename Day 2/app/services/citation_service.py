"""Citation verification service ensuring every citation maps to a stored corpus section."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Document, Section
from app.services.section_service import SectionService


@dataclass(frozen=True)
class CitationRecord:
    """Verified legal citation anchored to a stored database section."""

    section_id: int
    document_id: int
    document_title: str
    document_type: str
    section_number: str
    heading: str
    source_location: str
    page_number: int | None
    version: str | None
    excerpt: str
    viewer_url: str
    verified: bool = True

    def to_dict(self) -> dict[str, object]:
        """Serialize citation for JSON persistence or template rendering."""
        return asdict(self)


@dataclass(frozen=True)
class CitationValidationResult:
    """Outcome of validating a candidate citation against SQLite."""

    valid: bool
    citation: CitationRecord | None = None
    error: str | None = None


class CitationService:
    """Validates that every citation refers to an existing, matching corpus section."""

    def validate_section(
        self,
        db: Session,
        section_id: int | None = None,
        document_id: int | None = None,
        section_number: str | None = None,
        allowed_section_ids: set[int] | None = None,
    ) -> CitationValidationResult:
        """Validate a single section reference against the database and retrieved evidence."""
        section: Section | None = None

        normalized_number = (
            SectionService.normalize_section_number(section_number) if section_number is not None else None
        )

        if document_id is not None:
            doc_exists = db.scalar(select(Document.id).where(Document.id == document_id))
            if doc_exists is None:
                return CitationValidationResult(
                    valid=False,
                    error=f"Referenced document_id={document_id} does not exist in the imported legal corpus.",
                )

        if section_id is not None:
            stmt = select(Section).options(joinedload(Section.document)).where(Section.id == section_id)
            section = db.scalar(stmt)
        elif document_id is not None and normalized_number is not None:
            stmt = (
                select(Section)
                .options(joinedload(Section.document))
                .where(
                    Section.document_id == document_id,
                    Section.section_number.ilike(normalized_number),
                )
            )
            section = db.scalar(stmt)

        if section is None or section.document is None:
            return CitationValidationResult(
                valid=False,
                error="Referenced section does not exist in the imported legal corpus.",
            )

        if allowed_section_ids is not None and section.id not in allowed_section_ids:
            return CitationValidationResult(
                valid=False,
                error=(
                    f"Section {section.section_number} (section_id={section.id}) does not match any "
                    "retrieved supporting evidence for this query."
                ),
            )

        if document_id is not None and section.document_id != document_id:
            return CitationValidationResult(
                valid=False,
                error=(
                    f"Section {section.section_number} belongs to document_id={section.document_id}, "
                    f"not expected document_id={document_id}."
                ),
            )

        if normalized_number is not None and section.section_number.lower() != normalized_number.lower():
            return CitationValidationResult(
                valid=False,
                error=(
                    f"Stored section number '{section.section_number}' does not match "
                    f"cited section '{section_number}'."
                ),
            )

        if not section.full_text.strip():
            return CitationValidationResult(
                valid=False,
                error=f"Section {section.section_number} has empty source text.",
            )

        excerpt = self._build_excerpt(section.full_text)
        viewer_url = f"/documents/{section.document_id}#section-{section.id}"
        citation = CitationRecord(
            section_id=section.id,
            document_id=section.document_id,
            document_title=section.document.title,
            document_type=section.document.document_type,
            section_number=section.section_number,
            heading=section.heading,
            source_location=section.source_location,
            page_number=section.page_number,
            version=section.document.version,
            excerpt=excerpt,
            viewer_url=viewer_url,
            verified=True,
        )
        return CitationValidationResult(valid=True, citation=citation)

    def validate_sections(
        self,
        db: Session,
        sections: list[Section],
        allowed_section_ids: set[int] | None = None,
    ) -> tuple[list[CitationRecord], list[str]]:
        """Validate a batch of retrieved Section objects and filter out any invalid items."""
        verified: list[CitationRecord] = []
        errors: list[str] = []
        seen_ids: set[int] = set()

        for section in sections:
            if section.id in seen_ids:
                continue
            result = self.validate_section(
                db=db,
                section_id=section.id,
                document_id=section.document_id,
                section_number=section.section_number,
                allowed_section_ids=allowed_section_ids,
            )
            if result.valid and result.citation is not None:
                verified.append(result.citation)
                seen_ids.add(section.id)
            elif result.error:
                errors.append(result.error)

        return verified, errors

    @staticmethod
    def _build_excerpt(full_text: str, max_chars: int = 380) -> str:
        collapsed = " ".join(full_text.split())
        if len(collapsed) <= max_chars:
            return collapsed
        cutoff = collapsed[:max_chars].rsplit(" ", 1)[0]
        return f"{cutoff}..."
