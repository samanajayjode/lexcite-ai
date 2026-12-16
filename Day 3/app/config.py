"""Application configuration for LexCite AI."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv_if_present(env_path: Path) -> None:
    """Load simple KEY=VALUE entries from a local .env file if present."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


_load_dotenv_if_present(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    """Central configuration values for LexCite AI."""

    app_name: str = os.getenv("APP_NAME", "LexCite AI")
    app_env: str = os.getenv("APP_ENV", "development")
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    base_dir: Path = BASE_DIR
    raw_data_dir: Path = BASE_DIR / os.getenv("RAW_DATA_DIR", "data/raw")
    processed_data_dir: Path = BASE_DIR / os.getenv("PROCESSED_DATA_DIR", "data/processed")
    database_url: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'data' / 'processed' / 'lexcite.db').as_posix()}",
    )
    embedding_model_name: str = os.getenv("EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2")
    faiss_index_path: Path = BASE_DIR / os.getenv("FAISS_INDEX_PATH", "data/processed/chunks.faiss")
    faiss_meta_path: Path = BASE_DIR / os.getenv("FAISS_META_PATH", "data/processed/chunks_meta.json")
    keyword_weight: float = float(os.getenv("HYBRID_KEYWORD_WEIGHT", "0.4"))
    semantic_weight: float = float(os.getenv("HYBRID_SEMANTIC_WEIGHT", "0.6"))
    retrieval_top_k: int = int(os.getenv("RETRIEVAL_TOP_K", "5"))
    retrieval_candidate_k: int = int(os.getenv("RETRIEVAL_CANDIDATE_K", "15"))
    min_hybrid_score: float = float(os.getenv("EVIDENCE_MIN_HYBRID_SCORE", "0.28"))
    min_keyword_score: float = float(os.getenv("EVIDENCE_MIN_KEYWORD_SCORE", "0.15"))
    min_semantic_score: float = float(os.getenv("EVIDENCE_MIN_SEMANTIC_SCORE", "0.42"))
    min_query_term_overlap: float = float(os.getenv("EVIDENCE_MIN_QUERY_TERM_OVERLAP", "0.25"))
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = int(os.getenv("PORT", "8000"))


settings = Settings()
