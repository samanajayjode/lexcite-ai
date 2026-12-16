#!/bin/sh
set -eu

mkdir -p /app/data/raw /app/data/processed /app/models

# Populate raw PDFs into the raw volume if empty
if [ -d /app/seed/raw ] && [ -z "$(ls -A /app/data/raw 2>/dev/null || true)" ]; then
    echo "[lexcite-entrypoint] Seeding official PDFs into /app/data/raw..."
    cp -a /app/seed/raw/. /app/data/raw/
fi

# Populate local SentenceTransformer model cache into the models volume if empty
if [ -d /app/seed/models ] && [ -z "$(ls -A /app/models 2>/dev/null || true)" ]; then
    echo "[lexcite-entrypoint] Seeding cached embedding model into /app/models..."
    cp -a /app/seed/models/. /app/models/
fi

# Idempotent database and FAISS initialization: never overwrite an existing SQLite DB or user threads
if [ ! -f /app/data/processed/lexcite.db ]; then
    if [ -f /app/seed/processed/lexcite.db ]; then
        echo "[lexcite-entrypoint] Initializing clean corpus database and FAISS index into /app/data/processed..."
        cp -a /app/seed/processed/. /app/data/processed/
    else
        echo "[lexcite-entrypoint] Seed database not found; running scripts/import_corpus.py..."
        python /app/scripts/import_corpus.py
    fi
else
    echo "[lexcite-entrypoint] Existing database found; verifying schema and FAISS consistency without overwriting..."
    python - <<'PY'
import json
from pathlib import Path
from sqlalchemy import func, select
from app.config import settings
from app.database import get_session, init_db
from app.models import Chunk, Document, Section
from app.services.document_service import DocumentService
from app.services.keyword_search_service import KeywordSearchService
from app.services.semantic_search_service import SemanticSearchService

init_db()
with get_session() as db:
    doc_count = db.scalar(select(func.count(Document.id))) or 0
    sec_count = db.scalar(select(func.count(Section.id))) or 0
    chunk_count = db.scalar(select(func.count(Chunk.id))) or 0

    if doc_count == 0:
        print("[lexcite-entrypoint] Empty database detected; importing official corpus...")
        DocumentService().import_official_corpus(db=db, force_download=False)
        KeywordSearchService().build_fts_index(db)
        SemanticSearchService().build_faiss_index(db)
    else:
        fts_ok = KeywordSearchService().build_fts_index(db) if sec_count > 0 else 0
        idx_path = Path(settings.faiss_index_path)
        meta_path = Path(settings.faiss_meta_path)
        needs_faiss = not (idx_path.exists() and meta_path.exists())
        if not needs_faiss:
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                if len(meta.get("items", [])) != chunk_count:
                    needs_faiss = True
            except Exception:
                needs_faiss = True
        if needs_faiss and chunk_count > 0:
            print("[lexcite-entrypoint] Rebuilding missing/stale FAISS index from existing SQLite chunks...")
            SemanticSearchService().build_faiss_index(db)
        print(f"[lexcite-entrypoint] Verified corpus: docs={doc_count}, sections={sec_count}, chunks={chunk_count}, fts={fts_ok}")
PY
fi

exec uvicorn app.main:app --host "${HOST:-0.0.0.0}" --port "${PORT:-8000}"
