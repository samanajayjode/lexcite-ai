"""Extractive, corpus-grounded legal question-answering service (no LLM API key required)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Answer, Document, Section
from app.services.citation_service import CitationRecord, CitationService
from app.services.section_service import SectionService


_SECTION_REF_RE = re.compile(
    r"\b(?:section|sec\.?|rule)\s+(\d{1,3}[A-Z]{0,2})\b",
    re.IGNORECASE,
)

_OUT_OF_SCOPE_PATTERNS = (
    re.compile(r"\b(?:supreme\s+court|high\s+court|judgment|judgement|case\s+law|precedent|vs\.?|v\.)\b", re.I),
    re.compile(r"\b(?:gdpr|ccpa|hipaa|indian\s+penal\s+code|\bipc\b|bharatiya\s+nyaya\s+sanhita|\bbns\b|crpc|constitution\s+of\s+india)\b", re.I),
)


@dataclass
class AnswerResponse:
    """Structured QA response returned to routes and tests."""

    question: str
    answered: bool
    status: str  # "answered" | "not_found" | "out_of_scope" | "empty_corpus" | "invalid_input"
    summary_text: str
    key_points: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    citations: list[CitationRecord] = field(default_factory=list)
    error_message: str | None = None
    answer_id: int | None = None


class AnswerService:
    """Deterministic extractive QA flow verified strictly against stored sections."""

    def __init__(
        self,
        section_service: SectionService | None = None,
        citation_service: CitationService | None = None,
    ) -> None:
        self.section_service = section_service or SectionService()
        self.citation_service = citation_service or CitationService()

    def answer_question(
        self,
        db: Session,
        question: str,
        thread_id: int | None = None,
        persist: bool = True,
    ) -> AnswerResponse:
        """Retrieve relevant stored sections, validate citations, and generate an extractive answer."""
        cleaned_question = " ".join(question.split()).strip()
        if not cleaned_question:
            return AnswerResponse(
                question="",
                answered=False,
                status="invalid_input",
                summary_text="Please enter a legal research question.",
                error_message="Question cannot be empty.",
            )

        if any(pattern.search(cleaned_question) for pattern in _OUT_OF_SCOPE_PATTERNS):
            msg = (
                "Out of scope: LexCite AI answers questions strictly from its imported statutory corpus "
                "(IT Act 2000, DPDP Act 2023, IT Rules 2021, and DPDP Rules 2025). "
                "Case law, judgments, public legal advice, and laws outside this scope are excluded."
            )
            return self._finalize_refusal(db, cleaned_question, "out_of_scope", msg, thread_id, persist)

        total_sections = db.scalar(select(func.count(Section.id))) or 0
        total_docs = db.scalar(select(func.count(Document.id))) or 0
        if total_docs == 0 or total_sections == 0:
            msg = (
                "The legal corpus has not been imported into the database yet. "
                "Run the corpus import script before submitting questions."
            )
            return self._finalize_refusal(db, cleaned_question, "empty_corpus", msg, thread_id, persist)

        target_doc, missing_doc_label = self.section_service.match_document_from_query(db, cleaned_question)
        if missing_doc_label is not None:
            msg = (
                f"Source document unavailable: '{missing_doc_label}' is not currently present in the "
                "imported legal corpus. No statutory text could be retrieved."
            )
            return self._finalize_refusal(db, cleaned_question, "not_found", msg, thread_id, persist)

        sec_ref_match = _SECTION_REF_RE.search(cleaned_question)
        retrieved_sections: list[Section] = []

        if sec_ref_match:
            sec_num = sec_ref_match.group(1).upper()
            if target_doc is not None:
                found = self.section_service.get_section_by_number(db, target_doc.id, sec_num)
                if found is None:
                    msg = (
                        f"Retrieval failure: Section/Rule {sec_num} could not be located in "
                        f"'{target_doc.title}' within the imported corpus. LexCite AI cannot invent "
                        "provisions that are not present in the stored text."
                    )
                    return self._finalize_refusal(db, cleaned_question, "not_found", msg, thread_id, persist)
                retrieved_sections = [found]
            else:
                matches = self.section_service.find_sections_by_number_across_corpus(db, sec_num)
                if not matches:
                    msg = (
                        f"Retrieval failure: Section/Rule {sec_num} could not be located in any "
                        "imported document in the corpus."
                    )
                    return self._finalize_refusal(db, cleaned_question, "not_found", msg, thread_id, persist)
                retrieved_sections = matches[:3]
        else:
            scored = self.section_service.search_sections(
                db,
                cleaned_question,
                document_id=target_doc.id if target_doc else None,
                limit=3,
            )
            retrieved_sections = [sec for sec, _score in scored]

        if not retrieved_sections:
            msg = (
                "No supporting provision was found in the imported legal corpus for this query. "
                "Try specifying an Act/Rules title and section or rule number, or relevant statutory terms."
            )
            return self._finalize_refusal(db, cleaned_question, "not_found", msg, thread_id, persist)

        verified_citations, validation_errors = self.citation_service.validate_sections(db, retrieved_sections)
        if not verified_citations:
            msg = "Citation verification failed: " + (
                "; ".join(validation_errors) if validation_errors else "No verified corpus section available."
            )
            return self._finalize_refusal(db, cleaned_question, "not_found", msg, thread_id, persist)

        summary_text, key_points = self._compose_extractive_answer(retrieved_sections, verified_citations)
        warnings = self._build_commencement_and_version_warnings(verified_citations[0])

        answer_id: int | None = None
        if persist:
            record = Answer(
                thread_id=thread_id,
                question=cleaned_question,
                answer_text=summary_text,
                cited_sections=json.dumps([c.to_dict() for c in verified_citations]),
            )
            db.add(record)
            db.flush()
            answer_id = record.id

        return AnswerResponse(
            question=cleaned_question,
            answered=True,
            status="answered",
            summary_text=summary_text,
            key_points=key_points,
            warnings=warnings,
            citations=verified_citations,
            answer_id=answer_id,
        )

    def _compose_extractive_answer(
        self,
        sections: list[Section],
        citations: list[CitationRecord],
    ) -> tuple[str, list[str]]:
        """Build a concise, strictly extractive explanation from verified stored sections."""
        primary = sections[0]
        primary_citation = citations[0]
        unit_label = "Rule" if primary_citation.document_type.lower() == "rules" else "Section"

        heading_part = f" ({primary_citation.heading})" if primary_citation.heading else ""
        intro = (
            f"According to {unit_label} {primary_citation.section_number}{heading_part} of the "
            f"{primary_citation.document_title} [{primary_citation.source_location}]:"
        )

        clauses = self._extract_key_clauses(primary.full_text)
        body_excerpt = self._extract_operative_summary(primary.full_text)

        paragraphs = [intro, body_excerpt]
        if len(sections) > 1:
            others = ", ".join(
                f"{'Rule' if c.document_type.lower() == 'rules' else 'Section'} {c.section_number} ({c.document_title})"
                for c in citations[1:]
            )
            paragraphs.append(f"Additional matching corpus provisions: {others}.")

        if primary_citation.version:
            paragraphs.append(f"Source & commencement note: {primary_citation.version}")

        return "\n\n".join(paragraphs), clauses

    @staticmethod
    def _extract_operative_summary(full_text: str) -> str:
        """Extract the lead operative provision and closing penalty/effect clause from statutory text."""
        lines = [line.strip() for line in full_text.splitlines() if line.strip()]
        if not lines:
            return ""
        start_idx = 1 if len(lines) > 1 and re.match(r"^\d+[A-Z]?\.\s+", lines[0]) and len(lines[0]) < 140 else 0
        collected: list[str] = []
        char_count = 0
        for line in lines[start_idx:]:
            if collected and re.match(r"^\([a-z]{1,2}\)\s+", line):
                break
            collected.append(line)
            char_count += len(line)
            if char_count >= 520 or line.startswith("Explanation"):
                break

        lead = " ".join(collected)
        # If the section enumerates clauses and closes with a liability/penalty sentence before Explanation, include it
        closing_lines: list[str] = []
        in_closing = False
        for line in lines[start_idx:]:
            if re.match(r"^(?:he\s+shall|such\s+person\s+shall|shall\s+be\s+liable|shall\s+be\s+punished)\b", line, re.I):
                in_closing = True
            if in_closing:
                if line.startswith("Explanation"):
                    break
                closing_lines.append(line)
                if line.endswith("."):
                    break
        if closing_lines:
            closing_text = " ".join(closing_lines)
            if closing_text not in lead:
                return f"{lead} [...] {closing_text}"
        return lead

    @staticmethod
    def _extract_key_clauses(full_text: str, max_items: int = 10) -> list[str]:
        """Extract top-level statutory clauses/sub-clauses verbatim for scannable display."""
        clauses: list[str] = []
        current_clause: list[str] = []
        clause_start_re = re.compile(
            r"^(?:(?:\(\d+\)|\([a-z]{1,2}\))(?:\s+|$)|(?:Explanation|Provided\s+that)\b)"
        )

        for raw_line in full_text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if clause_start_re.match(line):
                if current_clause:
                    clauses.append(" ".join(current_clause))
                    if len(clauses) >= max_items:
                        return clauses
                current_clause = [line]
            elif current_clause:
                current_clause.append(line)

        if current_clause and len(clauses) < max_items:
            clauses.append(" ".join(current_clause))
        return clauses

    @staticmethod
    def _build_commencement_and_version_warnings(citation: CitationRecord) -> list[str]:
        """Generate truthful commencement and version caveats for the cited statutory provision."""
        warnings: list[str] = []
        title_lower = citation.document_title.lower()
        sec = citation.section_number.strip()

        if "information technology act, 2000" in title_lower and "original enactment" in title_lower:
            warnings.append(
                "Historical Version Warning: Retrieved from the original 9 June 2000 enactment (commenced 17 October 2000 "
                "vide G.S.R. 788(E)) — NOT current consolidated law. The 2008 Amendment Act PDF is an unsearchable image "
                "scan (0 parsed sections) and Jan Vishwas Act, 2023 amendments (Serial 32) are stored separately."
            )
        elif "digital personal data protection act, 2023" in title_lower and citation.document_type == "Act":
            phase1 = {"1", "2", "18", "19", "20", "21", "22", "23", "24", "25", "26", "35", "38", "39", "40", "41", "42", "43"}
            if sec in phase1:
                warnings.append(
                    "Commencement Status (G.S.R. 843(E)): In force since 13 November 2025 (for Section 1, sub-section (2) "
                    "commenced 13.11.2025)."
                )
            elif sec == "6":
                warnings.append(
                    "Phased Commencement Warning (G.S.R. 843(E)): Only Section 6(9) commenced after 1 year (13 November 2026). "
                    "Sections 6(1)–(8) and 6(10) are NOT YET IN FORCE and are scheduled to commence on 13 May 2027."
                )
            elif sec == "27":
                warnings.append(
                    "Phased Commencement Warning (G.S.R. 843(E)): Only Section 27(1)(d) commenced after 1 year (13 November 2026). "
                    "Remaining provisions of Section 27 are NOT YET IN FORCE until 13 May 2027."
                )
            elif sec == "44":
                warnings.append(
                    "Phased Commencement Warning (G.S.R. 843(E)): Sections 44(1) and 44(3) commenced on 13 November 2025. "
                    "Section 44(2) (omitting IT Act Section 43A and Section 87(2)(ob)) is NOT YET IN FORCE until 13 May 2027."
                )
            else:
                warnings.append(
                    "Commencement Warning (G.S.R. 843(E)): This provision has NOT YET COMMENCED as of 14 December 2026; "
                    "it is scheduled to take effect 18 months after 13 November 2025 (13 May 2027)."
                )
            if sec in {"9", "10"}:
                warnings.append(
                    "Order Note: See separate Digital Personal Data Protection (Removal of Difficulties) Order, 2026 "
                    "(S.O. 5458(E), 5 October 2026) regarding textual wording in Sections 9(1) and 10(2)(c)(ii)."
                )
        elif "digital personal data protection rules, 2025" in title_lower and citation.document_type == "Rules":
            phase1_rules = {"1", "2", "17", "18", "19", "20", "21", "Fourth Schedule", "Fifth Schedule", "Sixth Schedule"}
            phase2_rules = {"4", "First Schedule"}
            if sec in phase1_rules:
                warnings.append("Commencement Status (Rule 1(2)): In force since 13 November 2025.")
            elif sec in phase2_rules:
                warnings.append("Commencement Status (Rule 1(3)): Commenced after 1 year on 13 November 2026.")
            else:
                warnings.append(
                    "Commencement Warning (Rule 1(4)): This rule has NOT YET COMMENCED as of 14 December 2026; "
                    "it is scheduled to commence 18 months after 13 November 2025 (13 May 2027)."
                )
            if sec in {"1", "11", "12", "13", "23", "First Schedule", "Fifth Schedule"}:
                warnings.append(
                    "Corrigendum Note: See separate G.S.R. 892(E) (10 December 2025) for clerical corrections to G.S.R. 846(E)."
                )
        elif "intermediary guidelines" in title_lower and citation.document_type == "Rules":
            warnings.append(
                "Version Note: Consolidated text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating "
                "Corrigendum G.S.R. 148(E) dated 26.02.2026 (original pre-corrigendum PDF and G.S.R. 148(E) stored separately)."
            )
        elif citation.version:
            warnings.append(f"Version Note: {citation.version}")

        return warnings

    def _finalize_refusal(
        self,
        db: Session,
        question: str,
        status: str,
        message: str,
        thread_id: int | None,
        persist: bool,
    ) -> AnswerResponse:
        answer_id: int | None = None
        if persist:
            record = Answer(
                thread_id=thread_id,
                question=question,
                answer_text=message,
                cited_sections="[]",
            )
            db.add(record)
            db.flush()
            answer_id = record.id

        return AnswerResponse(
            question=question,
            answered=False,
            status=status,
            summary_text=message,
            key_points=[],
            citations=[],
            error_message=message,
            answer_id=answer_id,
        )
