"""Extractive, corpus-grounded legal question-answering service (no LLM API key required)."""

from __future__ import annotations

import json
import math
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Answer, Document, Section, Thread
from app.services.citation_service import CitationRecord, CitationService
from app.services.keyword_search_service import _QUERY_FILLER_WORDS
from app.services.retrieval_service import HybridRetrievalResult, HybridRetrievalService
from app.services.section_service import SectionService


_SECTION_REF_RE = re.compile(
    r"\b(section|sec\.?|rule)\s+(\d{1,3}(?!\d)[A-Z]{0,2})(?:\([^)]+\))*\b",
    re.IGNORECASE,
)

_SECTION_REF_LIST_RE = re.compile(
    r"\b(sections?|sec\.?|rules?)\s+"
    r"(\d{1,3}(?!\d)[A-Z]{0,2}(?:\([^)]+\))*"
    r"(?:\s*(?:,|and|&)\s*\d{1,3}(?!\d)[A-Z]{0,2}(?:\([^)]+\))*)*)\b",
    re.IGNORECASE,
)
_SINGLE_REF_NUM_RE = re.compile(r"\b(\d{1,3}(?!\d)[A-Z]{0,2})(?:\([^)]+\))*", re.IGNORECASE)
_SCHEDULE_EXPLICIT_RE = re.compile(
    r"\b(?:(First|Second|Third|Fourth|Fifth|Sixth|Seventh)\s+Schedule|(?:the)\s+Schedule)\b",
    re.IGNORECASE,
)
_SCHEDULE_INCORP_RE = re.compile(
    r"(?:set\s+out|specified|provided)\s+in\s+(?:Part\s+[A-Z]\s+of\s+)?(?:the\s+)?((?:(?:First|Second|Third|Fourth|Fifth|Sixth|Seventh)\s+)?Schedule)\b",
    re.IGNORECASE,
)
_SCHEDULE_DETAIL_INTENT_PREFIXES = (
    "condit",
    "standard",
    "obligat",
    "penalt",
    "quantif",
    "amount",
    "schedul",
    "criteria",
    "requir",
    "particular",
)

_OUT_OF_SCOPE_PATTERNS = (
    re.compile(r"\b(?:supreme\s+court|high\s+court|judgment|judgement|case\s+law|precedent|vs\.?|v\.)\b", re.I),
    re.compile(
        r"\b(?:gdpr|ccpa|hipaa|indian\s+penal\s+code|\bipc\b|bharatiya\s+nyaya\s+sanhita|\bbns\b|"
        r"bharatiya\s+nagarik\s+suraksha\s+sanhita|\bbnss\b|crpc|constitution\s+of\s+india|"
        r"sebi|securities\s+and\s+exchange\s+board|mutual\s+fund|capital\s+adequacy|"
        r"income\s+tax|copyright\s+act|patents?\s+act|trademarks?\s+act|"
        r"competition\s+act|insolvency\s+and\s+bankruptcy|rera|irdai|rbi\s+kyc|gold\s+loan)\b",
        re.I,
    ),
)

_UK_US_SPELLING_MAP = {
    "harbour": "harbor",
    "behaviour": "behavior",
    "behavioural": "behavioral",
    "organisational": "organizational",
    "organisation": "organization",
    "organisations": "organizations",
    "offence": "offense",
    "offences": "offenses",
    "defence": "defense",
    "licence": "license",
    "licences": "licenses",
    "unauthorised": "unauthorized",
    "authorised": "authorized",
    "authorisation": "authorization",
    "realised": "realized",
    "penalise": "penalize",
    "summarised": "summarized",
    "summarise": "summarize",
}

_DOC_TITLE_PHRASES_RE = re.compile(
    r"\b(?:"
    r"information\s+technology\s+\(intermediary\s+guidelines[^)]*\)\s+rules(?:,\s*\d{4})?"
    r"|intermediary\s+guidelines(?:\s+and\s+digital\s+media\s+ethics\s+code)?\s+rules(?:,\s*\d{4})?"
    r"|information\s+technology\s+act(?:,\s*\d{4})?"
    r"|it\s+act(?:,\s*\d{4})?"
    r"|it\s+rules(?:,\s*\d{4})?"
    r"|digital\s+personal\s+data\s+protection\s+act(?:,\s*\d{4})?"
    r"|dpdp\s+act(?:,\s*\d{4})?"
    r"|dpdpa(?:,\s*\d{4})?"
    r"|digital\s+personal\s+data\s+protection\s+rules(?:,\s*\d{4})?"
    r"|dpdp\s+rules(?:,\s*\d{4})?"
    r")\b",
    re.IGNORECASE,
)

_LEGAL_META_WORDS = {
    "act",
    "clause",
    "clauses",
    "digital",
    "enactment",
    "india",
    "indian",
    "law",
    "laws",
    "legal",
    "provision",
    "provisions",
    "regulate",
    "regulates",
    "regulated",
    "regulation",
    "rule",
    "rules",
    "sec",
    "section",
    "sections",
    "statute",
    "statutes",
    "statutory",
    "subsection",
    "2000",
    "2021",
    "2023",
    "2025",
    "2026",
}

_OPERATIVE_ACTION_STEMS = {
    "appeal",
    "appellat",
    "safeguard",
    "breach",
    "intimat",
    "report",
    "penalt",
    "compensat",
    "grievance",
    "redress",
}

_STATUTORY_EQUIVALENT_PREFIXES: dict[str, tuple[str, ...]] = {
    "duty": ("oblig",),
    "duties": ("oblig",),
    "duti": ("oblig",),
    "oblig": ("duti", "duty"),
    "obligat": ("duti", "duty"),
    "obligation": ("duti", "duty"),
    "report": ("intimat",),
    "reporting": ("intimat",),
    "intimat": ("report",),
}

_PENALTY_INTENT_PREFIXES = (
    "penalt",
    "fine",
    "punish",
    "crore",
    "rupee",
    "imprison",
    "schedule",
    "adjudicat",
    "compensat",
    "damag",
    "liabl",
)

_AUTHORITY_INTENT_PREFIXES = (
    "board",
    "committe",
    "tribun",
    "authorit",
    "power",
    "function",
)

_DIVISION_REF_RE = re.compile(r"\b(?:part|chapter)\s+(?:[ivxlcdm]+|\d+[a-z]*)\b", re.IGNORECASE)

_REGULATED_ENTITY_TERMS = ("intermediary", "publisher", "fiduciary")


@dataclass(frozen=True)
class AnswerClaim:
    """Single answer claim explicitly grounded to a verified citation and supporting passage."""

    claim_text: str
    citation_label: str
    section_id: int
    document_id: int
    viewer_url: str
    supporting_passage: str

    def to_dict(self) -> dict[str, object]:
        """Serialize claim attribution for API responses and templates."""
        return asdict(self)


@dataclass
class AnswerResponse:
    """Structured QA response returned to routes and tests."""

    question: str
    answered: bool
    status: str  # "answered" | "not_found" | "insufficient_evidence" | "out_of_scope" | "empty_corpus" | "invalid_input"
    summary_text: str
    key_points: list[str] = field(default_factory=list)
    claims: list[AnswerClaim] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    citations: list[CitationRecord] = field(default_factory=list)
    closest_sections: list[CitationRecord] = field(default_factory=list)
    evidence_note: str | None = None
    error_message: str | None = None
    answer_id: int | None = None


class AnswerService:
    """Deterministic grounded QA flow combining exact lookup, hybrid retrieval, and strict refusal."""

    def __init__(
        self,
        section_service: SectionService | None = None,
        citation_service: CitationService | None = None,
        retrieval_service: HybridRetrievalService | None = None,
    ) -> None:
        self.section_service = section_service or SectionService()
        self.citation_service = citation_service or CitationService()
        self.retrieval_service = retrieval_service or HybridRetrievalService(
            section_service=self.section_service,
        )

    def answer_question(
        self,
        db: Session,
        question: str,
        thread_id: int | None = None,
        persist: bool = True,
    ) -> AnswerResponse:
        """Retrieve stored sections, assess evidence sufficiency, validate citations, or refuse honestly."""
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

        matched_docs, missing_labels = self.section_service.match_documents_from_query(db, cleaned_question)
        if missing_labels:
            closest = self._get_verified_closest_sections(db=db, query=cleaned_question, document_id=None, limit=3)
            missing_str = ", ".join(f"'{lbl}'" for lbl in missing_labels)
            msg = (
                f"Source document unavailable: {missing_str} is not currently present in the "
                "imported legal corpus. LexCite AI cannot cite external or unimported legislation; "
                "any closest stored corpus provisions are shown strictly as reference only."
            )
            return self._finalize_refusal(
                db=db,
                question=cleaned_question,
                status="not_found",
                message=msg,
                thread_id=thread_id,
                persist=persist,
                closest_sections=closest,
                evidence_note=f"Requested external or unavailable instrument(s): {missing_str}.",
            )

        sec_refs = self._extract_section_references(cleaned_question)
        topic_tokens = self._extract_topic_tokens(cleaned_question)

        if len(sec_refs) > 1 or (sec_refs and len(matched_docs) > 1):
            return self._handle_multi_section_query(
                db=db,
                question=cleaned_question,
                sec_refs=sec_refs,
                matched_docs=matched_docs,
                topic_tokens=topic_tokens,
                thread_id=thread_id,
                persist=persist,
            )

        if sec_refs:
            ref_kind, sec_num = sec_refs[0]
            target_doc = matched_docs[0] if matched_docs else None
            # Prefer matching document type when query did not match or was unambiguous
            if target_doc is None and len(matched_docs) > 1:
                prefer_type = "Rules" if ref_kind.startswith("r") else "Act"
                target_doc = next((d for d in matched_docs if d.document_type == prefer_type), matched_docs[0])
            return self._handle_explicit_section_query(
                db=db,
                question=cleaned_question,
                sec_num=sec_num,
                target_doc=target_doc,
                topic_tokens=topic_tokens,
                thread_id=thread_id,
                persist=persist,
            )

        target_doc = matched_docs[0] if matched_docs else None
        return self._handle_hybrid_topical_query(
            db=db,
            question=cleaned_question,
            target_doc=target_doc,
            matched_docs=matched_docs,
            topic_tokens=topic_tokens,
            thread_id=thread_id,
            persist=persist,
        )

    @staticmethod
    def _extract_section_references(question: str) -> list[tuple[str, str]]:
        """Extract ordered (kind, section_number) pairs, supporting plural lists like 'Rules 3 and 7' and Schedules."""
        refs: list[tuple[str, str]] = []
        for match in _SECTION_REF_LIST_RE.finditer(question):
            ref_kind = match.group(1).lower()
            nums_segment = match.group(2)
            for num_match in _SINGLE_REF_NUM_RE.finditer(nums_segment):
                refs.append((ref_kind, num_match.group(1).upper()))
        for sched_match in _SCHEDULE_EXPLICIT_RE.finditer(question):
            ordinal = sched_match.group(1)
            sched_label = f"{ordinal.title()} Schedule" if ordinal else "The Schedule"
            if not any(existing_num.lower() == sched_label.lower() for _k, existing_num in refs):
                refs.append(("schedule", sched_label))
        return refs

    def _handle_multi_section_query(
        self,
        db: Session,
        question: str,
        sec_refs: list[tuple[str, str]],
        matched_docs: list[Document],
        topic_tokens: list[str],
        thread_id: int | None,
        persist: bool,
    ) -> AnswerResponse:
        """Resolve multiple explicit section/rule citations across one or more matched documents."""
        retrieved_sections: list[Section] = []
        seen_sec_ids: set[int] = set()
        missing_refs: list[str] = []

        for ref_kind, sec_num in sec_refs:
            prefer_type = "Rules" if ref_kind.startswith("r") else "Act"
            if ref_kind == "schedule" and matched_docs:
                # Preserve document order when resolving an explicit Schedule reference alongside Sections/Rules
                candidates = list(matched_docs)
                found = None
                for cand_doc in candidates:
                    found = self.section_service.get_section_by_number(db, cand_doc.id, sec_num)
                    if found is not None:
                        break
            else:
                # Rank candidate documents by statutory unit match ('Section'->Act, 'Rule'->Rules) and proximity in text
                candidates = list(matched_docs) if matched_docs else []
                if candidates:
                    candidates.sort(
                        key=lambda d: (
                            0 if d.document_type == prefer_type else 1,
                            d.id,
                        )
                    )
                    found = None
                    for cand_doc in candidates:
                        if prefer_type in {"Act", "Rules"} and any(d.document_type == prefer_type for d in candidates):
                            if cand_doc.document_type != prefer_type:
                                continue
                        found = self.section_service.get_section_by_number(db, cand_doc.id, sec_num)
                        if found is not None:
                            break
                else:
                    all_matches = [
                        s
                        for s in self.section_service.find_sections_by_number_across_corpus(db, sec_num)
                        if s.document is not None and s.document.document_type == prefer_type
                    ] or self.section_service.find_sections_by_number_across_corpus(db, sec_num)
                    found = self._rank_exact_matches_with_topic(all_matches, topic_tokens)[0] if all_matches else None

            if found is None:
                missing_refs.append(f"{'Rule' if prefer_type == 'Rules' else 'Section'} {sec_num}")
            elif found.id not in seen_sec_ids:
                retrieved_sections.append(found)
                seen_sec_ids.add(found.id)

        if not retrieved_sections:
            closest = self._get_verified_closest_sections(db=db, query=question, document_id=None, limit=3)
            msg = f"Retrieval failure: Referenced provision(s) {', '.join(missing_refs)} could not be located in the corpus."
            return self._finalize_refusal(
                db=db,
                question=question,
                status="not_found",
                message=msg,
                thread_id=thread_id,
                persist=persist,
                closest_sections=closest,
                evidence_note="None of the explicitly cited provisions were found.",
            )

        allowed_ids = {sec.id for sec in retrieved_sections}
        verified_citations, _errs = self.citation_service.validate_sections(
            db,
            retrieved_sections,
            allowed_section_ids=allowed_ids,
        )
        if not verified_citations:
            return self._finalize_refusal(db, question, "not_found", "Citation verification failed.", thread_id, persist)

        verified_ids = {c.section_id for c in verified_citations}
        verified_sections = [sec for sec in retrieved_sections if sec.id in verified_ids]

        if topic_tokens:
            combined_blob = "\n".join(f"{sec.heading}\n{sec.full_text}" for sec in verified_sections)
            matched_count = self._count_topic_matches(topic_tokens, combined_blob)
            if matched_count == 0 and not any(self._has_semantic_section_support(question, sec) for sec in verified_sections):
                msg = (
                    "Insufficient statutory evidence: the referenced sections were located, but their stored text "
                    "does not address the specific subject asked about."
                )
                return self._finalize_refusal(
                    db=db,
                    question=question,
                    status="insufficient_evidence",
                    message=msg,
                    thread_id=thread_id,
                    persist=persist,
                    closest_sections=verified_citations[:3],
                )

        supporting_passages = {
            sec.id: self._select_best_passage_for_section(sec, topic_tokens)
            for sec in verified_sections
        }
        note = "Multi-provision explicit lookup verified against SQLite corpus."
        if missing_refs:
            note += f" Note: unlocated reference(s): {', '.join(missing_refs)}."
        return self._build_grounded_success(
            db=db,
            question=question,
            sections=verified_sections,
            citations=verified_citations,
            supporting_passages=supporting_passages,
            evidence_note=note,
            thread_id=thread_id,
            persist=persist,
        )

    def _handle_explicit_section_query(
        self,
        db: Session,
        question: str,
        sec_num: str,
        target_doc: Document | None,
        topic_tokens: list[str],
        thread_id: int | None,
        persist: bool,
    ) -> AnswerResponse:
        """Resolve an explicit section/rule question and verify topical fit when asked about a claim."""
        retrieved_sections: list[Section] = []
        if target_doc is not None:
            found = self.section_service.get_section_by_number(db, target_doc.id, sec_num)
            if found is None:
                closest = self._get_verified_closest_sections(
                    db=db,
                    query=question,
                    document_id=target_doc.id,
                    limit=3,
                )
                msg = (
                    f"Retrieval failure: Section/Rule {sec_num} could not be located in "
                    f"'{target_doc.title}' within the imported corpus. LexCite AI cannot invent "
                    "provisions that are not present in the stored text."
                )
                return self._finalize_refusal(
                    db=db,
                    question=question,
                    status="not_found",
                    message=msg,
                    thread_id=thread_id,
                    persist=persist,
                    closest_sections=closest,
                    evidence_note=f"Section/Rule {sec_num} is absent from '{target_doc.title}'.",
                )
            retrieved_sections = [found]
        else:
            matches = self.section_service.find_sections_by_number_across_corpus(db, sec_num)
            if not matches:
                closest = self._get_verified_closest_sections(db=db, query=question, document_id=None, limit=3)
                msg = (
                    f"Retrieval failure: Section/Rule {sec_num} could not be located in any "
                    "imported document in the corpus."
                )
                return self._finalize_refusal(
                    db=db,
                    question=question,
                    status="not_found",
                    message=msg,
                    thread_id=thread_id,
                    persist=persist,
                    closest_sections=closest,
                    evidence_note=f"Section/Rule {sec_num} is absent from the corpus.",
                )
            retrieved_sections = self._rank_exact_matches_with_topic(matches, topic_tokens)[:3]

        # When an explicit Rule/Section directly incorporates a named Schedule for its substantive conditions/standards/penalties,
        # include that same-document Schedule provision when the user asks about those operational criteria.
        if len(retrieved_sections) == 1:
            q_words = set(re.findall(r"[A-Za-z0-9]+", question.lower()))
            if any(w.startswith(_SCHEDULE_DETAIL_INTENT_PREFIXES) for w in q_words):
                primary = retrieved_sections[0]
                seen_sched_ids = {primary.id}
                for sched_match in _SCHEDULE_INCORP_RE.finditer(primary.full_text):
                    sched_raw = " ".join(sched_match.group(1).split()).strip()
                    sched_lookup = "The Schedule" if sched_raw.lower() == "schedule" else sched_raw.title()
                    sched_sec = self.section_service.get_section_by_number(db, primary.document_id, sched_lookup)
                    if sched_sec is not None and sched_sec.id not in seen_sched_ids:
                        retrieved_sections.append(sched_sec)
                        seen_sched_ids.add(sched_sec.id)

        allowed_ids = {sec.id for sec in retrieved_sections}
        verified_citations, validation_errors = self.citation_service.validate_sections(
            db,
            retrieved_sections,
            allowed_section_ids=allowed_ids,
        )
        if not verified_citations:
            msg = "Citation verification failed: " + (
                "; ".join(validation_errors) if validation_errors else "No verified corpus section available."
            )
            return self._finalize_refusal(db, question, "not_found", msg, thread_id, persist)

        verified_ids = {c.section_id for c in verified_citations}
        verified_sections = [sec for sec in retrieved_sections if sec.id in verified_ids]

        # If user asked a claim/topic question about a specific section ("What does Section 43 say about X?"),
        # confirm the stored text actually addresses topic X rather than blindly answering with unrelated wording.
        if topic_tokens:
            primary_sec = verified_sections[0]
            matched_count = self._count_topic_matches(topic_tokens, f"{primary_sec.heading}\n{primary_sec.full_text}")
            if matched_count == 0 and not self._has_semantic_section_support(question, primary_sec):
                msg = (
                    f"Insufficient statutory evidence: Section/Rule {verified_citations[0].section_number} of "
                    f"'{verified_citations[0].document_title}' was located in the corpus, but its stored text "
                    "does not contain supporting provisions addressing the specific subject asked about. "
                    "Inspect the closest stored provision below directly."
                )
                return self._finalize_refusal(
                    db=db,
                    question=question,
                    status="insufficient_evidence",
                    message=msg,
                    thread_id=thread_id,
                    persist=persist,
                    closest_sections=verified_citations[:3],
                    evidence_note=(
                        f"Exact section found (Section/Rule {verified_citations[0].section_number}), "
                        "but 0 substantive query terms or semantic support matched the requested topic."
                    ),
                )

        supporting_passages = {
            sec.id: self._select_best_passage_for_section(sec, topic_tokens)
            for sec in verified_sections
        }
        return self._build_grounded_success(
            db=db,
            question=question,
            sections=verified_sections,
            citations=verified_citations,
            supporting_passages=supporting_passages,
            evidence_note="Exact section/rule lookup verified against SQLite corpus.",
            thread_id=thread_id,
            persist=persist,
        )

    def _handle_hybrid_topical_query(
        self,
        db: Session,
        question: str,
        target_doc: Document | None,
        topic_tokens: list[str],
        thread_id: int | None,
        persist: bool,
        matched_docs: list[Document] | None = None,
    ) -> AnswerResponse:
        """Route topical legal questions through single- or multi-document hybrid retrieval."""
        candidate_k = max(settings.retrieval_candidate_k, settings.retrieval_top_k, 12)
        docs_to_search = matched_docs if matched_docs and len(matched_docs) > 1 else ([target_doc] if target_doc else [])

        if len(docs_to_search) > 1:
            hybrid_hits: list[HybridRetrievalResult] = []
            per_doc_k = max(candidate_k, 10)
            for doc in docs_to_search:
                per_doc_hits = self.retrieval_service.retrieve(
                    db=db,
                    query=question,
                    document_id=doc.id,
                    top_k=per_doc_k,
                    auto_detect_document=False,
                )
                hybrid_hits.extend(per_doc_hits)
        else:
            hybrid_hits = self.retrieval_service.retrieve(
                db=db,
                query=question,
                document_id=target_doc.id if target_doc else None,
                top_k=candidate_k,
                auto_detect_document=False,
            )
        if not hybrid_hits:
            msg = (
                "No supporting provision was found in the imported legal corpus for this query. "
                "Try specifying an Act/Rules title and section or rule number, or relevant statutory terms."
            )
            return self._finalize_refusal(
                db=db,
                question=question,
                status="not_found",
                message=msg,
                thread_id=thread_id,
                persist=persist,
                evidence_note="Hybrid retrieval returned 0 candidates.",
            )

        retrieved_ids = {hit.section_id for hit in hybrid_hits}
        verified_pairs: list[tuple[HybridRetrievalResult, Section, CitationRecord]] = []

        for hit in hybrid_hits:
            sec = self.section_service.get_section_by_id(db, hit.section_id)
            if sec is None:
                continue
            validation = self.citation_service.validate_section(
                db=db,
                section_id=sec.id,
                document_id=hit.document_id,
                section_number=hit.section_number,
                allowed_section_ids=retrieved_ids,
            )
            if validation.valid and validation.citation is not None:
                verified_pairs.append((hit, sec, validation.citation))

        if not verified_pairs:
            msg = (
                "Citation verification failed: retrieved candidates did not pass database integrity "
                "verification. No unverified provision may be cited."
            )
            return self._finalize_refusal(db, question, "not_found", msg, thread_id, persist)

        if topic_tokens:
            idf_weights, token_dfs, total_sections = self._compute_corpus_topic_stats(db, topic_tokens)
        else:
            idf_weights, token_dfs, total_sections = {}, {}, 0

        target_doc_matched = bool(docs_to_search)
        sufficient_pairs = [
            pair for pair in verified_pairs
            if self._is_candidate_sufficient(
                pair[0],
                pair[1],
                topic_tokens,
                idf_weights=idf_weights,
                target_doc_matched=target_doc_matched,
            )
        ]

        if not sufficient_pairs:
            closest = [citation for _hit, _sec, citation in verified_pairs[:3]]
            top_hit = verified_pairs[0][0]
            msg = (
                "Insufficient statutory evidence: the imported corpus does not contain clear supporting "
                "provisions answering this question. LexCite AI will not extrapolate beyond stored text. "
                "Up to three closest stored sections are listed below for direct inspection."
            )
            note = (
                f"Top candidate did not satisfy evidence thresholds "
                f"(hybrid={top_hit.hybrid_score:.2f}, keyword={top_hit.keyword_score:.2f}, "
                f"semantic={top_hit.semantic_score:.2f})."
            )
            return self._finalize_refusal(
                db=db,
                question=question,
                status="insufficient_evidence",
                message=msg,
                thread_id=thread_id,
                persist=persist,
                closest_sections=closest,
                evidence_note=note,
            )

        if len(docs_to_search) > 1:
            # Rank within each matched document and retain top sufficient provisions across documents.
            selected_pairs = self._select_multi_document_pairs(
                question=question,
                sufficient_pairs=sufficient_pairs,
                docs_to_search=docs_to_search,
                idf_weights=idf_weights,
                token_dfs=token_dfs,
                total_sections=total_sections,
                topic_tokens=topic_tokens,
            )
        else:
            ranked_pairs = self._rank_sufficient_candidates(
                question=question,
                sufficient_pairs=sufficient_pairs,
                idf_weights=idf_weights,
                topic_tokens=topic_tokens,
            )
            selected_pairs = self._filter_supporting_candidates(
                question=question,
                ranked_pairs=ranked_pairs,
                idf_weights=idf_weights,
                token_dfs=token_dfs,
                total_sections=total_sections,
                topic_tokens=topic_tokens,
            )
        sections = [sec for _hit, sec, _cit in selected_pairs]
        citations = [cit for _hit, _sec, cit in selected_pairs]
        supporting_passages: dict[int, str] = {}
        for hit, sec, _cit in selected_pairs:
            if topic_tokens and (len(sec.chunks) > 1 or len(sec.full_text) > 900):
                supporting_passages[sec.id] = self._select_best_passage_for_section(sec, topic_tokens)
            else:
                supporting_passages[sec.id] = hit.best_chunk.strip() or self._select_best_passage_for_section(
                    sec,
                    topic_tokens,
                )
        top_hit = selected_pairs[0][0]
        note = (
            f"Hybrid evidence verified (hybrid={top_hit.hybrid_score:.2f}, "
            f"keyword={top_hit.keyword_score:.2f}, semantic={top_hit.semantic_score:.2f})."
        )
        return self._build_grounded_success(
            db=db,
            question=question,
            sections=sections,
            citations=citations,
            supporting_passages=supporting_passages,
            evidence_note=note,
            thread_id=thread_id,
            persist=persist,
        )

    def _select_multi_document_pairs(
        self,
        question: str,
        sufficient_pairs: list[tuple[HybridRetrievalResult, Section, CitationRecord]],
        docs_to_search: list[Document],
        idf_weights: dict[str, float],
        token_dfs: dict[str, int],
        total_sections: int,
        topic_tokens: list[str],
        max_citations: int = 4,
    ) -> list[tuple[HybridRetrievalResult, Section, CitationRecord]]:
        """Rank sufficient candidates per matched document and preserve supporting evidence from each."""
        selected: list[tuple[HybridRetrievalResult, Section, CitationRecord]] = []
        seen_ids: set[int] = set()

        # First ensure the strongest sufficient provision from each matched document is retained
        ranked_per_doc: list[list[tuple[HybridRetrievalResult, Section, CitationRecord]]] = []
        for doc in docs_to_search:
            doc_pairs = [p for p in sufficient_pairs if p[1].document_id == doc.id]
            if not doc_pairs:
                continue
            ranked_doc = self._rank_sufficient_candidates(
                question=question,
                sufficient_pairs=doc_pairs,
                idf_weights=idf_weights,
                topic_tokens=topic_tokens,
            )
            ranked_per_doc.append(ranked_doc)
            top_pair = ranked_doc[0]
            if top_pair[1].id not in seen_ids:
                selected.append(top_pair)
                seen_ids.add(top_pair[1].id)

        # Fill any remaining slots up to max_citations using global ranking across sufficient hits
        if len(selected) < max_citations:
            global_ranked = self._rank_sufficient_candidates(
                question=question,
                sufficient_pairs=sufficient_pairs,
                idf_weights=idf_weights,
                topic_tokens=topic_tokens,
            )
            filtered = self._filter_supporting_candidates(
                question=question,
                ranked_pairs=global_ranked,
                idf_weights=idf_weights,
                token_dfs=token_dfs,
                total_sections=total_sections,
                topic_tokens=topic_tokens,
                max_citations=max_citations,
            )
            for pair in filtered:
                if len(selected) >= max_citations:
                    break
                if pair[1].id not in seen_ids:
                    selected.append(pair)
                    seen_ids.add(pair[1].id)

        return selected[:max_citations]

    def _is_candidate_sufficient(
        self,
        hit: HybridRetrievalResult,
        section: Section,
        topic_tokens: list[str],
        idf_weights: dict[str, float] | None = None,
        target_doc_matched: bool = False,
    ) -> bool:
        """Assess evidence sufficiency using scores, text availability, and IDF-weighted topical relevance."""
        if not section.full_text.strip() or not hit.best_chunk.strip():
            return False

        searchable_text = f"{section.heading}\n{section.full_text}"
        if topic_tokens and idf_weights:
            total_idf = sum(idf_weights.get(t, 1.0) for t in topic_tokens) or float(len(topic_tokens))
            idf_cov = (
                sum(idf_weights.get(t, 1.0) for t in topic_tokens if self._token_matches_text(t, searchable_text))
                / total_idf
            )
        else:
            idf_cov = 1.0

        # Score signal check (avoid bypassing semantic floor on weak generic-keyword matches)
        has_semantic_signal = hit.semantic_score > 0.0
        if has_semantic_signal:
            score_ok = (
                hit.hybrid_score >= settings.min_hybrid_score
                and (
                    hit.semantic_score >= settings.min_semantic_score
                    or (hit.keyword_score >= 0.55 and idf_cov >= 0.45)
                )
            )
        else:
            score_ok = hit.keyword_score >= settings.min_keyword_score

        if not score_ok:
            return False

        if not topic_tokens:
            return True

        matched_count = self._count_topic_matches(topic_tokens, searchable_text)
        overlap_ratio = matched_count / len(topic_tokens)

        if has_semantic_signal:
            # Accept when meaningful IDF-weighted topic coverage OR high-confidence semantic match
            min_idf_cov = 0.34 if idf_weights else 0.0
            if matched_count >= 1 and overlap_ratio >= settings.min_query_term_overlap and idf_cov >= min_idf_cov:
                return True
            if hit.semantic_score >= 0.56 and hit.hybrid_score >= 0.34:
                return True
            # Noisy-query safeguard: explicitly scoped to a named corpus document with strong BM25 + heading alignment
            if target_doc_matched and matched_count >= 3 and hit.keyword_score >= 0.70 and hit.hybrid_score >= 0.55:
                head_hits = self._count_topic_matches(topic_tokens, section.heading)
                if head_hits >= 1 or "observe" in topic_tokens and "observance" in section.heading.lower():
                    return True
            return False

        # In keyword-only mode, require explicit topical term coverage
        required_ratio = max(settings.min_query_term_overlap, 0.35)
        return matched_count >= 1 and overlap_ratio >= required_ratio

    def _compute_corpus_topic_stats(
        self,
        db: Session,
        topic_tokens: list[str],
    ) -> tuple[dict[str, float], dict[str, int], int]:
        """Compute corpus-wide IDF weights and document frequencies across all stored Sections."""
        if not topic_tokens:
            return {}, {}, 0
        rows = db.execute(select(Section.heading, Section.full_text)).all()
        total_sections = max(1, len(rows))
        section_blobs = [f"{heading or ''}\n{full_text or ''}" for heading, full_text in rows]

        weights: dict[str, float] = {}
        dfs: dict[str, int] = {}
        for tok in topic_tokens:
            df = sum(1 for blob in section_blobs if self._token_matches_text(tok, blob))
            dfs[tok] = df
            weights[tok] = math.log(1.0 + (total_sections + 0.5) / (df + 0.5))
        return weights, dfs, total_sections

    def _compute_topic_idf_weights(
        self,
        db: Session,
        topic_tokens: list[str],
    ) -> dict[str, float]:
        """Convenience wrapper returning corpus-wide IDF weights."""
        weights, _dfs, _total = self._compute_corpus_topic_stats(db, topic_tokens)
        return weights

    @staticmethod
    def _token_or_equiv_matches_text(
        token: str,
        text_tokens: set[str],
        text_stems: set[str],
        stem_fn,
    ) -> float:
        """Return 1.0 for direct/stem match, 0.85 for statutory synonym match, else 0.0."""
        tok = token.lower()
        tok_stem = stem_fn(tok)
        if tok in text_tokens or tok_stem in text_stems:
            return 1.0
        equiv_prefixes = _STATUTORY_EQUIVALENT_PREFIXES.get(tok) or _STATUTORY_EQUIVALENT_PREFIXES.get(tok_stem)
        if equiv_prefixes and any(w.startswith(equiv_prefixes) for w in text_tokens):
            return 0.85
        return 0.0

    def _compute_weighted_alignment(
        self,
        section: Section,
        topic_tokens: list[str],
        idf_weights: dict[str, float],
    ) -> tuple[float, float]:
        """Return (topic_coverage, heading_focus_f1) scores in [0.0, 1.0]."""
        if not topic_tokens:
            return 1.0, 0.0
        total_idf = sum(idf_weights.values()) or float(len(topic_tokens))
        searchable_text = f"{section.heading}\n{section.full_text}"
        text_tokens = set(re.findall(r"[A-Za-z0-9]+", searchable_text.lower()))
        text_stems = {self._stem_token(t) for t in text_tokens}
        topic_cov = (
            sum(
                idf_weights.get(t, 1.0)
                * self._token_or_equiv_matches_text(t, text_tokens, text_stems, self._stem_token)
                for t in topic_tokens
            )
            / total_idf
        )

        if not section.heading.strip():
            return topic_cov, 0.0

        head_tokens = set(re.findall(r"[A-Za-z0-9]+", section.heading.lower()))
        head_stems = {self._stem_token(t) for t in head_tokens}
        heading_cov = (
            sum(
                idf_weights.get(t, 1.0)
                * self._token_or_equiv_matches_text(t, head_tokens, head_stems, self._stem_token)
                for t in topic_tokens
            )
            / total_idf
        )
        heading_words = [
            w
            for w in re.findall(r"[A-Za-z0-9]+", section.heading.lower())
            if len(w) > 1 and w not in _QUERY_FILLER_WORDS
        ]
        if not heading_words or heading_cov == 0.0:
            return topic_cov, 0.0

        topic_stems = {self._stem_token(t) for t in topic_tokens}
        topic_raw = {t.lower() for t in topic_tokens}
        matched_head_words = 0.0
        for w in heading_words:
            w_stem = self._stem_token(w)
            if w in topic_raw or w_stem in topic_stems:
                matched_head_words += 1.0
            else:
                equivs = _STATUTORY_EQUIVALENT_PREFIXES.get(w) or _STATUTORY_EQUIVALENT_PREFIXES.get(w_stem)
                if equivs and any(t.startswith(equivs) for t in topic_raw):
                    matched_head_words += 0.85
        heading_precision = matched_head_words / len(heading_words)
        if heading_precision == 0.0:
            return topic_cov, 0.0

        heading_focus = (2.0 * heading_cov * heading_precision) / (heading_cov + heading_precision)
        return topic_cov, heading_focus

    @staticmethod
    def _matches_queried_regulated_entity(question: str, section: Section) -> bool:
        """Check whether candidate text matches regulated statutory entities named in the query."""
        q_lower = question.lower()
        blob = f"{section.heading}\n{section.full_text}".lower()

        for entity in _REGULATED_ENTITY_TERMS:
            if entity in q_lower:
                if entity == "intermediary":
                    if "intermediary" not in blob and "social media" not in blob:
                        return False
                elif entity not in blob:
                    return False

        if "social media" in q_lower and "intermediary" not in blob and "social media" not in blob:
            return False

        return True

    def _compute_operative_action_alignment(
        self,
        question: str,
        section: Section,
        topic_tokens: list[str],
        idf_weights: dict[str, float],
    ) -> tuple[bool, float, float]:
        """Compute entity consistency and IDF-weighted operative-action alignment in text and heading."""
        entity_ok = self._matches_queried_regulated_entity(question, section)
        action_tokens = [
            tok
            for tok in topic_tokens
            if tok in _OPERATIVE_ACTION_STEMS or self._stem_token(tok) in _OPERATIVE_ACTION_STEMS
        ]
        if not action_tokens or not entity_ok:
            return entity_ok, 0.0, 0.0

        total_action_idf = sum(idf_weights.get(t, 1.0) for t in action_tokens) or float(len(action_tokens))
        full_blob = f"{section.heading}\n{section.full_text}"
        full_tokens = set(re.findall(r"[A-Za-z0-9]+", full_blob.lower()))
        full_stems = {self._stem_token(t) for t in full_tokens}
        head_tokens = set(re.findall(r"[A-Za-z0-9]+", section.heading.lower()))
        head_stems = {self._stem_token(t) for t in head_tokens}
        action_text_cov = (
            sum(
                idf_weights.get(t, 1.0)
                * self._token_or_equiv_matches_text(t, full_tokens, full_stems, self._stem_token)
                for t in action_tokens
            )
            / total_action_idf
        )
        action_head_cov = (
            sum(
                idf_weights.get(t, 1.0)
                * self._token_or_equiv_matches_text(t, head_tokens, head_stems, self._stem_token)
                for t in action_tokens
            )
            / total_action_idf
        )
        return True, action_text_cov, action_head_cov

    def _rank_sufficient_candidates(
        self,
        question: str,
        sufficient_pairs: list[tuple[HybridRetrievalResult, Section, CitationRecord]],
        idf_weights: dict[str, float],
        topic_tokens: list[str],
    ) -> list[tuple[HybridRetrievalResult, Section, CitationRecord]]:
        """Prioritize substantive entity/action matches over derivative penalty schedules or authority powers."""
        if len(sufficient_pairs) <= 1 or not topic_tokens:
            return list(sufficient_pairs)

        q_words = set(re.findall(r"[A-Za-z0-9]+", question.lower()))
        has_penalty_intent = any(w.startswith(_PENALTY_INTENT_PREFIXES) for w in q_words)
        has_authority_intent = any(w.startswith(_AUTHORITY_INTENT_PREFIXES) for w in q_words)

        def _sort_key(
            pair: tuple[HybridRetrievalResult, Section, CitationRecord],
        ) -> tuple[float, float, float, float, int, int]:
            hit, sec, _cit = pair
            cov, heading_focus = self._compute_weighted_alignment(sec, topic_tokens, idf_weights)
            entity_ok, act_text, act_head = self._compute_operative_action_alignment(
                question,
                sec,
                topic_tokens,
                idf_weights,
            )
            action_adjustment = (0.08 * act_text) + (0.06 * act_head) if entity_ok else -0.05

            sec_num_low = sec.section_number.strip().lower()
            head_low = sec.heading.strip().lower()
            role_adjustment = 0.0
            if not has_penalty_intent and (
                sec_num_low.endswith("schedule") or head_low in {"penalties", "penalty", "the schedule"}
            ):
                role_adjustment -= 0.09
            elif not has_authority_intent and head_low.startswith(
                ("powers and functions", "power to make", "powers of")
            ):
                role_adjustment -= 0.06

            composite = (
                hit.hybrid_score
                + (0.06 * cov)
                + (0.06 * heading_focus)
                + action_adjustment
                + role_adjustment
            )
            return (composite, cov, heading_focus, hit.hybrid_score, -sec.document_id, -sec.id)

        return sorted(sufficient_pairs, key=_sort_key, reverse=True)

    def _filter_supporting_candidates(
        self,
        question: str,
        ranked_pairs: list[tuple[HybridRetrievalResult, Section, CitationRecord]],
        idf_weights: dict[str, float],
        token_dfs: dict[str, int],
        total_sections: int,
        topic_tokens: list[str],
        max_citations: int = 3,
    ) -> list[tuple[HybridRetrievalResult, Section, CitationRecord]]:
        """Retain genuine supporting provisions and prune generic, definitional, or cross-regime noise."""
        if len(ranked_pairs) <= 1:
            return list(ranked_pairs[:max_citations])

        primary_hit, primary_sec, _ = ranked_pairs[0]
        primary_cov, _ = self._compute_weighted_alignment(primary_sec, topic_tokens, idf_weights)

        specific_tokens: list[str] = []
        spec_idf: dict[str, float] = {}
        primary_spec_cov = 0.0
        if len(topic_tokens) >= 3 and total_sections > 0:
            freq_cutoff = max(6.0, 0.18 * total_sections)
            non_generic = [t for t in topic_tokens if token_dfs.get(t, 0) < freq_cutoff]
            if len(non_generic) < 2:
                # Fallback in small/uniform corpora: keep the higher-IDF half (at least 2 tokens)
                ranked_by_idf = sorted(
                    topic_tokens,
                    key=lambda t: (-idf_weights.get(t, 0.0), topic_tokens.index(t)),
                )
                non_generic = ranked_by_idf[: max(2, (len(topic_tokens) + 1) // 2)]
            specific_tokens = non_generic
            spec_idf = {t: idf_weights.get(t, 1.0) for t in specific_tokens}
            primary_spec_cov, _ = self._compute_weighted_alignment(primary_sec, specific_tokens, spec_idf)

        definitional_headings = {"definitions", "interpretation", "short title and commencement"}
        def _is_introductory_heading(heading_text: str) -> bool:
            low = heading_text.strip().lower()
            return low in definitional_headings or low.startswith("short title")

        primary_is_operative = not _is_introductory_heading(primary_sec.heading)
        q_words = set(re.findall(r"[A-Za-z0-9]+", question.lower()))
        has_penalty_intent = any(w.startswith(_PENALTY_INTENT_PREFIXES) for w in q_words)
        primary_is_penalty = primary_sec.section_number.strip().lower().endswith("schedule") or (
            primary_sec.heading.strip().lower() in {"penalties", "penalty", "the schedule"}
        )
        _, primary_act_cov, _ = self._compute_operative_action_alignment(
            question,
            primary_sec,
            topic_tokens,
            idf_weights,
        )

        selected: list[tuple[HybridRetrievalResult, Section, CitationRecord]] = [ranked_pairs[0]]
        for pair in ranked_pairs[1:]:
            if len(selected) >= max_citations:
                break
            hit, sec, _ = pair

            if primary_hit.semantic_score > 0.0:
                if hit.hybrid_score < primary_hit.hybrid_score - 0.12:
                    continue
                if hit.semantic_score < max(settings.min_semantic_score, primary_hit.semantic_score - 0.12):
                    continue
            elif hit.keyword_score < primary_hit.keyword_score - 0.20:
                continue

            if primary_is_operative and _is_introductory_heading(sec.heading):
                continue

            if not has_penalty_intent and not primary_is_penalty and (
                sec.section_number.strip().lower().endswith("schedule")
                or sec.heading.strip().lower() in {"penalties", "penalty", "the schedule"}
            ):
                continue

            if self._has_statutory_context_conflict(question, primary_sec, sec):
                continue

            if primary_act_cov > 0.0:
                cand_entity_ok, cand_act_cov, _ = self._compute_operative_action_alignment(
                    question,
                    sec,
                    topic_tokens,
                    idf_weights,
                )
                if not cand_entity_ok or cand_act_cov == 0.0:
                    continue

            if len(topic_tokens) >= 3:
                cov, _heading_focus = self._compute_weighted_alignment(sec, topic_tokens, idf_weights)
                min_rel_cov = max(settings.min_query_term_overlap, primary_cov * 0.60)
                if cov < min_rel_cov:
                    continue

                if primary_spec_cov > 0.0 and specific_tokens:
                    spec_cov, _ = self._compute_weighted_alignment(sec, specific_tokens, spec_idf)
                    min_spec_cov = max(0.35, primary_spec_cov * 0.55)
                    if spec_cov < min_spec_cov:
                        continue

            selected.append(pair)
        return selected

    @staticmethod
    def _has_statutory_context_conflict(
        question: str,
        primary_section: Section,
        candidate_section: Section,
    ) -> bool:
        """Prevent cross-regime citations (e.g. publisher Code of Ethics rules on intermediary GAC queries)."""
        q_lower = question.lower()
        p_blob = f"{primary_section.heading}\n{primary_section.full_text}".lower()
        c_blob = f"{candidate_section.heading}\n{candidate_section.full_text}".lower()

        p_intermediary = "intermediary" in p_blob
        c_has_intermediary_scope = "intermediary" in c_blob or "social media" in c_blob
        c_publisher_only = (
            "publisher" in c_blob
            and ("code of ethics" in c_blob or "self-regulating" in c_blob)
            and not c_has_intermediary_scope
        )
        q_targets_intermediary = any(
            marker in q_lower
            for marker in ("intermediary", "social media", "grievance officer", "user")
        )
        if p_intermediary and q_targets_intermediary and c_publisher_only:
            return True

        p_publisher_only = (
            "publisher" in p_blob
            and ("code of ethics" in p_blob or "self-regulating" in p_blob)
            and "intermediary" not in p_blob
        )
        q_targets_publisher = any(
            marker in q_lower
            for marker in ("publisher", "code of ethics", "self-regulating", "oversight mechanism")
        )
        if p_publisher_only and q_targets_publisher and c_has_intermediary_scope and "publisher" not in c_blob:
            return True

        return False

    def _get_verified_closest_sections(
        self,
        db: Session,
        query: str,
        document_id: int | None,
        limit: int = 3,
    ) -> list[CitationRecord]:
        """Retrieve and verify up to `limit` closest stored sections when refusing a query."""
        cleaned = _SECTION_REF_RE.sub(" ", query)
        cleaned = " ".join(cleaned.split()).strip() or query
        hits = self.retrieval_service.retrieve(
            db=db,
            query=cleaned,
            document_id=document_id,
            top_k=limit,
            auto_detect_document=False,
        )
        if not hits:
            return []

        retrieved_ids = {hit.section_id for hit in hits}
        closest: list[CitationRecord] = []
        seen: set[int] = set()
        for hit in hits:
            if hit.section_id in seen:
                continue
            validation = self.citation_service.validate_section(
                db=db,
                section_id=hit.section_id,
                document_id=hit.document_id,
                section_number=hit.section_number,
                allowed_section_ids=retrieved_ids,
            )
            if validation.valid and validation.citation is not None:
                closest.append(validation.citation)
                seen.add(hit.section_id)
            if len(closest) >= limit:
                break
        return closest

    def _has_semantic_section_support(self, query: str, section: Section) -> bool:
        """Check whether semantic retrieval places the target section cleanly above threshold."""
        try:
            sem_hits = self.retrieval_service.semantic_service.search(
                query=query,
                document_id=section.document_id,
                limit=5,
            )
        except Exception:
            return False
        return any(
            hit.section_id == section.id and hit.score >= settings.min_semantic_score
            for hit in sem_hits
        )

    def _build_grounded_success(
        self,
        db: Session,
        question: str,
        sections: list[Section],
        citations: list[CitationRecord],
        supporting_passages: dict[int, str],
        evidence_note: str,
        thread_id: int | None,
        persist: bool,
    ) -> AnswerResponse:
        """Compose extractive explanation, claim-to-passage mappings, warnings, and persist answer."""
        summary_text, key_points, claims = self._compose_extractive_answer(
            sections=sections,
            citations=citations,
            supporting_passages=supporting_passages,
        )

        warnings: list[str] = []
        for citation in citations:
            for warn in self._build_commencement_and_version_warnings(citation):
                if warn not in warnings:
                    warnings.append(warn)

        answer_id: int | None = None
        if persist:
            if thread_id is not None:
                thread = db.get(Thread, thread_id)
                if thread is None:
                    raise ValueError(f"Research thread {thread_id} does not exist.")
                thread.updated_at = datetime.now(timezone.utc)
            record = Answer(
                thread_id=thread_id,
                question=question,
                answer_text=summary_text,
                cited_sections=json.dumps([c.to_dict() for c in citations]),
                answered=True,
                status="answered",
                warnings_json=json.dumps(warnings),
                claims_json=json.dumps([c.to_dict() for c in claims]),
                key_points_json=json.dumps(key_points),
                closest_sections_json="[]",
                evidence_note=evidence_note,
            )
            db.add(record)
            db.flush()
            answer_id = record.id

        return AnswerResponse(
            question=question,
            answered=True,
            status="answered",
            summary_text=summary_text,
            key_points=key_points,
            claims=claims,
            warnings=warnings,
            citations=citations,
            closest_sections=[],
            evidence_note=evidence_note,
            answer_id=answer_id,
        )

    def _compose_extractive_answer(
        self,
        sections: list[Section],
        citations: list[CitationRecord],
        supporting_passages: dict[int, str] | None = None,
    ) -> tuple[str, list[str], list[AnswerClaim]]:
        """Build grounded explanatory prose, verbatim clauses, and claim-to-passage links."""
        primary = sections[0]
        primary_citation = citations[0]
        unit_label = "Rule" if primary_citation.document_type.lower() == "rules" else "Section"

        heading_part = f" ({primary_citation.heading})" if primary_citation.heading else ""
        intro = (
            f"Based solely on the stored text of {unit_label} {primary_citation.section_number}{heading_part} "
            f"of the {primary_citation.document_title} [{primary_citation.source_location}]:"
        )

        clauses = self._extract_key_clauses(primary.full_text)
        body_excerpt = self._extract_operative_summary(primary.full_text)

        claims: list[AnswerClaim] = []
        for sec, cit in zip(sections, citations):
            u_label = "Rule" if cit.document_type.lower() == "rules" else "Section"
            cite_label = f"{u_label} {cit.section_number}, {cit.document_title} ({cit.source_location})"
            passage = (supporting_passages or {}).get(sec.id) or self._extract_operative_summary(sec.full_text)
            excerpt_for_claim = self._extract_operative_summary(sec.full_text) or cit.excerpt
            head_txt = f" — {cit.heading}" if cit.heading else ""
            claims.append(
                AnswerClaim(
                    claim_text=f"{u_label} {cit.section_number}{head_txt}: {excerpt_for_claim}",
                    citation_label=cite_label,
                    section_id=cit.section_id,
                    document_id=cit.document_id,
                    viewer_url=cit.viewer_url,
                    supporting_passage=self._trim_passage(passage),
                )
            )

        paragraphs = [intro, body_excerpt]
        if len(sections) > 1:
            act_items: list[str] = []
            rules_items: list[str] = []
            other_items: list[str] = []
            for sec, cit in zip(sections, citations):
                u_label = "Rule" if cit.document_type.lower() == "rules" else "Section"
                head_txt = f" ({cit.heading})" if cit.heading else ""
                raw_passage = (supporting_passages or {}).get(sec.id) or self._extract_operative_summary(sec.full_text)
                short_passage = self._trim_passage(raw_passage, max_chars=260)
                line = f"{u_label} {cit.section_number}{head_txt} of {cit.document_title}: \"{short_passage}\""
                if cit.document_type.lower() == "act":
                    act_items.append(line)
                elif cit.document_type.lower() == "rules":
                    rules_items.append(line)
                else:
                    other_items.append(line)

            if act_items and rules_items:
                paragraphs.append(
                    "Statutory duties under the Act vs. operational requirements under the Rules: "
                    + "Act statutory provision — " + "; ".join(act_items) + ". "
                    + "Rules operational requirements — " + "; ".join(rules_items) + "."
                )
                if other_items:
                    paragraphs.append("Additional supporting corpus provisions: " + "; ".join(other_items) + ".")
            else:
                others = "; ".join(
                    f"{'Rule' if c.document_type.lower() == 'rules' else 'Section'} {c.section_number} "
                    f"({c.heading or c.document_title}) in {c.document_title}"
                    for c in citations[1:]
                )
                paragraphs.append(f"Additional supporting corpus provisions: {others}.")

        if primary_citation.version:
            paragraphs.append(f"Source & commencement note: {primary_citation.version}")

        return "\n\n".join(paragraphs), clauses, claims

    @staticmethod
    def _extract_topic_tokens(question: str) -> list[str]:
        """Extract substantive topic words after stripping section refs, document names, and filler."""
        stripped = _SECTION_REF_RE.sub(" ", question)
        stripped = _DIVISION_REF_RE.sub(" ", stripped)
        stripped = _DOC_TITLE_PHRASES_RE.sub(" ", stripped)
        raw_tokens = re.findall(r"[A-Za-z0-9]+", stripped.lower())
        seen: set[str] = set()
        result: list[str] = []
        for tok in raw_tokens:
            if tok in _QUERY_FILLER_WORDS or tok in _LEGAL_META_WORDS:
                continue
            if len(tok) <= 1 and not tok.isdigit():
                continue
            if tok not in seen:
                seen.add(tok)
                result.append(tok)
        return result

    @staticmethod
    def _stem_token(token: str) -> str:
        """Lightweight deterministic suffix & UK/US spelling normalization for statutory matching."""
        t = token.lower()
        t = _UK_US_SPELLING_MAP.get(t, t)
        if len(t) > 5 and t.endswith("ies"):
            t = t[:-3] + "y"
        elif len(t) > 4 and t.endswith(("sses", "shes", "ches", "xes", "zes")):
            t = t[:-2]
        elif len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
            t = t[:-1]
        t = _UK_US_SPELLING_MAP.get(t, t)

        if len(t) > 6 and t.endswith("ion"):
            return t[:-3]
        if len(t) > 5 and t.endswith("ing"):
            return t[:-3]
        if len(t) > 4 and t.endswith("ed"):
            return t[:-2]
        return t

    def _token_matches_text(self, token: str, text_blob: str) -> bool:
        """Check whether a single query token appears in text_blob (exact or stemmed)."""
        text_tokens = set(re.findall(r"[A-Za-z0-9]+", text_blob.lower()))
        text_stems = {self._stem_token(t) for t in text_tokens}
        tok = token.lower()
        return tok in text_tokens or self._stem_token(tok) in text_stems

    def _count_topic_matches(self, topic_tokens: list[str], text_blob: str) -> int:
        """Count how many substantive topic tokens appear (exact or stemmed) in the text."""
        text_tokens = set(re.findall(r"[A-Za-z0-9]+", text_blob.lower()))
        text_stems = {self._stem_token(t) for t in text_tokens}
        matches = 0
        for tok in topic_tokens:
            stem = self._stem_token(tok)
            if tok in text_tokens or stem in text_stems:
                matches += 1
        return matches

    def _rank_exact_matches_with_topic(
        self,
        matches: list[Section],
        topic_tokens: list[str],
    ) -> list[Section]:
        """When an ambiguous section number spans acts, prefer matches aligned with query terms."""
        if not topic_tokens or len(matches) <= 1:
            return matches
        return sorted(
            matches,
            key=lambda sec: (
                -self._count_topic_matches(topic_tokens, f"{sec.heading}\n{sec.full_text}"),
                sec.document_id,
                sec.id,
            ),
        )

    def _select_best_passage_for_section(self, section: Section, topic_tokens: list[str]) -> str:
        """Pick the highest-relevance statutory clause or chunk supporting a section citation."""
        if topic_tokens:
            clauses = self._extract_key_clauses(section.full_text, max_items=25)
            # Only consider substantive numbered clauses (skip bare "Illustrations." headers or short fragments)
            top_clauses = [c for c in clauses if re.match(r"^\(\d+\)\s+\S", c) and len(c) >= 40]
            if len(top_clauses) > 1:
                best_clause = ""
                best_score = 0.0
                for clause in top_clauses:
                    c_tokens = set(re.findall(r"[A-Za-z0-9]+", clause.lower()))
                    c_stems = {self._stem_token(t) for t in c_tokens}
                    score = 0.0
                    for tok in topic_tokens:
                        w = 2.0 if self._stem_token(tok) in _OPERATIVE_ACTION_STEMS else 1.0
                        score += w * self._token_or_equiv_matches_text(tok, c_tokens, c_stems, self._stem_token)
                    if score > best_score:
                        best_score = score
                        best_clause = clause
                if best_score >= 2.0:
                    return best_clause

        if section.chunks:
            best = section.chunks[0].content
            best_score = -1.0
            for chunk in section.chunks:
                if topic_tokens:
                    c_tokens = set(re.findall(r"[A-Za-z0-9]+", chunk.content.lower()))
                    c_stems = {self._stem_token(t) for t in c_tokens}
                    score = sum(
                        (2.0 if self._stem_token(tok) in _OPERATIVE_ACTION_STEMS else 1.0)
                        * self._token_or_equiv_matches_text(tok, c_tokens, c_stems, self._stem_token)
                        for tok in topic_tokens
                    )
                else:
                    score = 0.0
                if score > best_score:
                    best_score = score
                    best = chunk.content
            return best
        return section.full_text

    @staticmethod
    def _trim_passage(passage: str, max_chars: int = 420) -> str:
        collapsed = " ".join(passage.split())
        if len(collapsed) <= max_chars:
            return collapsed
        cutoff = collapsed[:max_chars].rsplit(" ", 1)[0]
        return f"{cutoff}..."

    @staticmethod
    def _extract_operative_summary(full_text: str) -> str:
        """Extract complete lead operative provision and closing penalty/effect clause from statutory text."""
        lines = [line.strip() for line in full_text.splitlines() if line.strip()]
        if not lines:
            return ""
        first_has_clause = bool(
            re.search(r"(?:\(\d+\)|\([a-z]\)|[—–]\s*\S{3,}|\b(?:shall|may|if|where|provided|means)\b)", lines[0], re.I)
        )
        start_idx = (
            1
            if len(lines) > 1 and re.match(r"^\d+[A-Z]?\.\s+", lines[0]) and len(lines[0]) < 140 and not first_has_clause
            else 0
        )
        collected: list[str] = []
        char_count = 0
        for line in lines[start_idx:]:
            current_lead = " ".join(collected).strip()
            incomplete_intro = bool(current_lead) and (
                current_lead.endswith(("—", "–", ":", ",", "-")) or len(current_lead) < 120
            )
            if (
                collected
                and not incomplete_intro
                and (re.match(r"^\([a-z]{1,2}\)\s+", line) or line.startswith("Explanation"))
            ):
                break
            if line.startswith("Explanation"):
                break
            collected.append(line)
            char_count += len(line)
            if char_count >= 520:
                break
            if incomplete_intro and char_count >= 380 and line.endswith((".", ";")):
                break

        lead = " ".join(collected)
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
        closest_sections: list[CitationRecord] | None = None,
        evidence_note: str | None = None,
    ) -> AnswerResponse:
        answer_id: int | None = None
        closest_list = closest_sections or []
        if persist:
            if thread_id is not None:
                thread = db.get(Thread, thread_id)
                if thread is None:
                    raise ValueError(f"Research thread {thread_id} does not exist.")
                thread.updated_at = datetime.now(timezone.utc)
            record = Answer(
                thread_id=thread_id,
                question=question,
                answer_text=message,
                cited_sections="[]",
                answered=False,
                status=status,
                warnings_json="[]",
                claims_json="[]",
                key_points_json="[]",
                closest_sections_json=json.dumps([c.to_dict() for c in closest_list]),
                evidence_note=evidence_note,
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
            claims=[],
            citations=[],
            closest_sections=closest_list,
            evidence_note=evidence_note,
            error_message=message,
            answer_id=answer_id,
        )
