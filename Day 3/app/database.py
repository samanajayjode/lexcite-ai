"""Database engine, session management, and initialization helpers."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def _enable_sqlite_foreign_keys(dbapi_connection: Any, _connection_record: Any) -> None:
    """Ensure SQLite enforces foreign key constraints on every connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def create_db_engine(database_url: str | None = None) -> Engine:
    """Create a configured SQLAlchemy engine for SQLite or compatible URLs."""
    url = database_url or settings.database_url
    connect_args: dict[str, Any] = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        if url.startswith("sqlite:///") and not url.endswith(":memory:"):
            db_file = Path(url.removeprefix("sqlite:///"))
            db_file.parent.mkdir(parents=True, exist_ok=True)

    db_engine = create_engine(url, connect_args=connect_args, future=True)
    if url.startswith("sqlite"):
        event.listen(db_engine, "connect", _enable_sqlite_foreign_keys)
    return db_engine


engine = create_db_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def _ensure_day3_sqlite_columns(conn: Any) -> None:
    """Safely add Day 3 columns to existing SQLite threads/answers tables if missing."""
    thread_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(threads)")).fetchall()}
    if "description" not in thread_cols:
        conn.execute(text("ALTER TABLE threads ADD COLUMN description TEXT"))
    if "updated_at" not in thread_cols:
        conn.execute(text("ALTER TABLE threads ADD COLUMN updated_at DATETIME"))
        conn.execute(text("UPDATE threads SET updated_at = created_at WHERE updated_at IS NULL"))

    answer_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(answers)")).fetchall()}
    migrations = [
        ("answered", "BOOLEAN NOT NULL DEFAULT 1"),
        ("status", "VARCHAR(64) NOT NULL DEFAULT 'answered'"),
        ("warnings_json", "TEXT NOT NULL DEFAULT '[]'"),
        ("claims_json", "TEXT NOT NULL DEFAULT '[]'"),
        ("key_points_json", "TEXT NOT NULL DEFAULT '[]'"),
        ("closest_sections_json", "TEXT NOT NULL DEFAULT '[]'"),
        ("evidence_note", "TEXT"),
    ]
    for col_name, col_def in migrations:
        if col_name not in answer_cols:
            conn.execute(text(f"ALTER TABLE answers ADD COLUMN {col_name} {col_def}"))


def init_db(target_engine: Engine | None = None) -> None:
    """Create all database tables and FTS5 index if they do not already exist."""
    import app.models  # noqa: F401  # Register ORM models with Base.metadata

    resolved_engine = target_engine or engine
    Base.metadata.create_all(bind=resolved_engine)
    if resolved_engine.dialect.name == "sqlite":
        with resolved_engine.begin() as conn:
            _ensure_day3_sqlite_columns(conn)
            conn.execute(
                text(
                    """
                    CREATE VIRTUAL TABLE IF NOT EXISTS sections_fts USING fts5(
                        section_id UNINDEXED,
                        document_id UNINDEXED,
                        section_number,
                        heading,
                        full_text,
                        tokenize='porter unicode61'
                    )
                    """
                )
            )


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_session(session_factory: sessionmaker[Session] | None = None) -> Generator[Session, None, None]:
    """Reusable transactional session context manager for scripts and services."""
    factory = session_factory or SessionLocal
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
