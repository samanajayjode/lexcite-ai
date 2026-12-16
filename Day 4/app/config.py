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


def _resolve_path(raw_value: str, base_dir: Path) -> Path:
    """Resolve either an absolute container/host path or a BASE_DIR-relative path."""
    candidate = Path(raw_value)
    return candidate if candidate.is_absolute() else base_dir / candidate


@dataclass(frozen=True)
class Settings:
    """Central configuration values for LexCite AI."""

    app_name: str = os.getenv("APP_NAME", "LexCite AI")
    app_env: str = os.getenv("APP_ENV", "development")
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    secret_key: str = os.getenv("SECRET_KEY", "")
    base_dir: Path = BASE_DIR
    raw_data_dir: Path = _resolve_path(os.getenv("RAW_DATA_DIR", "data/raw"), BASE_DIR)
    processed_data_dir: Path = _resolve_path(os.getenv("PROCESSED_DATA_DIR", "data/processed"), BASE_DIR)
    database_url: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'data' / 'processed' / 'lexcite.db').as_posix()}",
    )
    embedding_model_name: str = os.getenv("EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2")
    model_cache_dir: str = os.getenv("HF_HOME", os.getenv("SENTENCE_TRANSFORMERS_HOME", ""))
    faiss_index_path: Path = _resolve_path(os.getenv("FAISS_INDEX_PATH", "data/processed/chunks.faiss"), BASE_DIR)
    faiss_meta_path: Path = _resolve_path(os.getenv("FAISS_META_PATH", "data/processed/chunks_meta.json"), BASE_DIR)
    llm_api_endpoint: str = os.getenv("LLM_API_ENDPOINT", "")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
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
    session_cookie_name: str = os.getenv("SESSION_COOKIE_NAME", "lexcite_session")
    csrf_cookie_name: str = os.getenv("CSRF_COOKIE_NAME", "lexcite_csrf")
    session_max_age_seconds: int = int(os.getenv("SESSION_MAX_AGE_SECONDS", str(8 * 3600)))
    session_cookie_secure: str = os.getenv("SESSION_COOKIE_SECURE", "auto").strip().lower()
    admin_username: str = os.getenv("LEXCITE_ADMIN_USERNAME", "").strip()
    admin_password: str = os.getenv("LEXCITE_ADMIN_PASSWORD", "")
    admin_full_name: str = os.getenv("LEXCITE_ADMIN_FULL_NAME", "Workspace Administrator").strip()
    max_upload_size_mb: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "25"))
    max_question_length: int = int(os.getenv("MAX_QUESTION_LENGTH", "2000"))
    max_search_query_length: int = int(os.getenv("MAX_SEARCH_QUERY_LENGTH", "300"))

    @property
    def is_production(self) -> bool:
        """Return True when running in production mode without debug exposure."""
        return self.app_env.strip().lower() == "production" and not self.debug


settings = Settings()
