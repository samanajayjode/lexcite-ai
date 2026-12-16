"""SQLAlchemy ORM models for legal documents, sections, chunks, threads, answers, and pinned sections."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Document(Base):
    """Official legal document metadata and processing state."""

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    document_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    authority: Mapped[str] = mapped_column(String(256), nullable=False)
    publication_date: Mapped[str | None] = mapped_column(String(64), nullable=True)
    version: Mapped[str | None] = mapped_column(String(256), nullable=True)
    download_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False, unique=True)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    processing_status: Mapped[str] = mapped_column(String(64), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)

    sections: Mapped[list[Section]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="Section.id",
    )


class Section(Base):
    """Parsed legal section or rule preserving exact statutory text and provenance."""

    __tablename__ = "sections"
    __table_args__ = (
        UniqueConstraint("document_id", "section_number", name="uq_document_section_number"),
        Index("ix_sections_document_section", "document_id", "section_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_number: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    heading: Mapped[str] = mapped_column(String(512), nullable=False, default="")
    full_text: Mapped[str] = mapped_column(Text, nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_location: Mapped[str] = mapped_column(String(256), nullable=False)

    document: Mapped[Document] = relationship(back_populates="sections")
    chunks: Mapped[list[Chunk]] = relationship(
        back_populates="section",
        cascade="all, delete-orphan",
        order_by="Chunk.chunk_index",
    )
    pinned_sections: Mapped[list[PinnedSection]] = relationship(
        back_populates="section",
        cascade="all, delete-orphan",
    )


class Chunk(Base):
    """Section-aligned text chunk supporting future retrieval pipelines."""

    __tablename__ = "chunks"
    __table_args__ = (
        UniqueConstraint("section_id", "chunk_index", name="uq_section_chunk_index"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    section_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("sections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False)

    section: Mapped[Section] = relationship(back_populates="chunks")


class Thread(Base):
    """Research thread grouping legal questions and pinned sections for a client matter."""

    __tablename__ = "threads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    matter_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
    )

    answers: Mapped[list[Answer]] = relationship(
        back_populates="thread",
        cascade="all, delete-orphan",
        order_by="Answer.id",
    )
    pinned_sections: Mapped[list[PinnedSection]] = relationship(
        back_populates="thread",
        cascade="all, delete-orphan",
        order_by="PinnedSection.created_at, PinnedSection.id",
    )


class Answer(Base):
    """Recorded question-answering output and serialized verified section citations."""

    __tablename__ = "answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    thread_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("threads.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer_text: Mapped[str] = mapped_column(Text, nullable=False)
    cited_sections: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    answered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="answered")
    warnings_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    claims_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    key_points_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    closest_sections_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    evidence_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)

    thread: Mapped[Thread | None] = relationship(back_populates="answers")


class PinnedSection(Base):
    """Statutory section pinned to a specific research matter (duplicate-prevented)."""

    __tablename__ = "pinned_sections"
    __table_args__ = (
        UniqueConstraint("thread_id", "section_id", name="uq_thread_pinned_section"),
        Index("ix_pinned_thread_section", "thread_id", "section_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    thread_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("threads.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("sections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)

    thread: Mapped[Thread] = relationship(back_populates="pinned_sections")
    section: Mapped[Section] = relationship(back_populates="pinned_sections")


class EvaluationRun(Base):
    """Persisted benchmark execution metadata and aggregated summary metrics."""

    __tablename__ = "evaluation_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_name: Mapped[str] = mapped_column(String(256), nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(64), nullable=False, default="1.0.0")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="running", index=True)
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_questions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    supported_questions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unsupported_questions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    correct_supported: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    incorrect_supported: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    correct_refusals: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    incorrect_refusals: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    metrics_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    results: Mapped[list[EvaluationResult]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="EvaluationResult.id",
    )


class EvaluationResult(Base):
    """Individual question benchmark outcome, latency, and citation accuracy record."""

    __tablename__ = "evaluation_results"
    __table_args__ = (
        Index("ix_eval_results_run_qid", "run_id", "question_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("evaluation_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[str] = mapped_column(String(64), nullable=False)
    category: Mapped[str] = mapped_column(String(128), nullable=False)
    support_status: Mapped[str] = mapped_column(String(32), nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    expected_document: Mapped[str] = mapped_column(String(512), nullable=False, default="")
    expected_section_ids_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    expected_section_numbers_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    expected_sections_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    actual_answered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    actual_status: Mapped[str] = mapped_column(String(64), nullable=False, default="not_found")
    actual_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    actual_citations_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    missing_expected_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    incorrect_citations_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    citation_exists_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    citation_total_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    citation_supported_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    expected_section_recall: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    expected_section_precision: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    has_citation_error: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    latency_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    relevance_explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")

    run: Mapped[EvaluationRun] = relationship(back_populates="results")


class User(Base):
    """Application user account with salted scrypt password hash and role."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="associate")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
