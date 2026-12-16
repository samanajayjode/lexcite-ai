"""SQLAlchemy ORM models for legal documents, sections, chunks, threads, answers, and pinned sections."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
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
