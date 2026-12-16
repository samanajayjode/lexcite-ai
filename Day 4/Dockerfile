FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TOKENIZERS_PARALLELISM=false \
    APP_ENV=production \
    DEBUG=false \
    HOST=0.0.0.0 \
    PORT=8000 \
    DATABASE_URL=sqlite:////app/data/processed/lexcite.db \
    RAW_DATA_DIR=/app/data/raw \
    PROCESSED_DATA_DIR=/app/data/processed \
    FAISS_INDEX_PATH=/app/data/processed/chunks.faiss \
    FAISS_META_PATH=/app/data/processed/chunks_meta.json \
    HF_HOME=/app/models \
    SENTENCE_TRANSFORMERS_HOME=/app/models

WORKDIR /app

# libgomp1 is required by faiss-cpu OpenMP runtime on Debian slim
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --upgrade pip \
    && pip install --no-cache-dir -r /app/requirements.txt

COPY app /app/app
COPY scripts /app/scripts
COPY data/raw /app/data/raw
COPY data/evaluation /app/data/evaluation
COPY .env.example README.md CHANGELOG.md docker-entrypoint.sh /app/

RUN sed -i 's/\r$//' /app/docker-entrypoint.sh \
    && chmod +x /app/docker-entrypoint.sh \
    && mkdir -p /app/data/processed /app/models /app/seed/raw /app/seed/processed /app/seed/models

# Build clean pre-seeded SQLite corpus, FTS5 index, FAISS index, and offline embedding cache
RUN cp -a /app/data/raw/. /app/seed/raw/ \
    && HF_HOME=/app/seed/models SENTENCE_TRANSFORMERS_HOME=/app/seed/models \
       python /app/scripts/import_corpus.py \
    && HF_HOME=/app/seed/models SENTENCE_TRANSFORMERS_HOME=/app/seed/models \
       python -c "import sqlite3, faiss, json; from pathlib import Path; \
         c=sqlite3.connect('/app/data/processed/lexcite.db'); \
         d=c.execute('SELECT COUNT(*) FROM documents').fetchone()[0]; \
         s=c.execute('SELECT COUNT(*) FROM sections').fetchone()[0]; \
         ch=c.execute('SELECT COUNT(*) FROM chunks').fetchone()[0]; \
         f=c.execute('SELECT COUNT(*) FROM sections_fts').fetchone()[0]; \
         idx=faiss.read_index('/app/data/processed/chunks.faiss'); \
         assert (d, s, ch, f, idx.ntotal) == (13, 206, 364, 206, 364), (d, s, ch, f, idx.ntotal); \
         print('Verified build seed corpus:', d, s, ch, f, idx.ntotal)" \
    && mv /app/data/processed/* /app/seed/processed/ \
    && useradd --create-home --shell /bin/sh appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=25s --retries=3 \
    CMD python -c "import sys, urllib.request; r = urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=5); sys.exit(0 if r.status == 200 else 1)"

ENTRYPOINT ["/app/docker-entrypoint.sh"]
