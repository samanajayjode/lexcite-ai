"""Local semantic retrieval service backed by Sentence Transformers and FAISS."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import faiss
import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.models import Chunk, Section


class TextEncoder(Protocol):
    """Protocol for embedding models or deterministic test encoders."""

    def encode(
        self,
        sentences: list[str],
        batch_size: int = 32,
        show_progress_bar: bool = False,
        convert_to_numpy: bool = True,
        normalize_embeddings: bool = False,
    ) -> np.ndarray:
        """Encode a sequence of texts into a 2D float array."""


@dataclass(frozen=True)
class SemanticSearchResult:
    """Single FAISS semantic search hit preserving exact statutory metadata and text."""

    chunk_id: int
    section_id: int
    document_id: int
    document_title: str
    document_type: str
    section_number: str
    heading: str
    chunk_content: str
    full_text: str
    page_number: int | None
    source_location: str
    score: float


def normalize_vectors(vectors: np.ndarray) -> np.ndarray:
    """L2-normalize a 2D float32 matrix safely so inner product equals cosine similarity."""
    arr = np.ascontiguousarray(vectors, dtype=np.float32)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    if arr.size == 0:
        return arr
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    safe_norms = np.maximum(norms, 1e-12)
    return np.ascontiguousarray(arr / safe_norms, dtype=np.float32)


def format_chunk_for_embedding(
    document_title: str,
    document_type: str,
    section_number: str,
    heading: str,
    chunk_content: str,
) -> str:
    """Build context-enriched text for embedding without altering stored legal text."""
    unit = "Rule" if document_type.lower() == "rules" else "Section"
    header = f"{document_title} | {unit} {section_number}"
    if heading.strip():
        header = f"{header}: {heading.strip()}"
    return f"{header}\n{chunk_content}"


def _hash_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class SemanticSearchService:
    """Local vector search using Sentence Transformers and FAISS IndexFlatIP."""

    def __init__(
        self,
        model_name: str | None = None,
        index_path: Path | None = None,
        meta_path: Path | None = None,
        encoder: TextEncoder | None = None,
    ) -> None:
        self.model_name = model_name or settings.embedding_model_name
        self.index_path = Path(index_path or settings.faiss_index_path)
        self.meta_path = Path(meta_path or settings.faiss_meta_path)
        self._encoder: TextEncoder | None = encoder
        self._index: faiss.Index | None = None
        self._metadata: list[dict[str, Any]] = []

    def get_encoder(self) -> TextEncoder:
        """Lazily load the SentenceTransformer model on CPU, preferring local cache."""
        if self._encoder is None:
            from sentence_transformers import SentenceTransformer

            try:
                self._encoder = SentenceTransformer(self.model_name, device="cpu", local_files_only=True)
            except Exception:
                self._encoder = SentenceTransformer(self.model_name, device="cpu")
        return self._encoder

    def _encode_texts(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, 0), dtype=np.float32)
        encoder = self.get_encoder()
        raw_vectors = encoder.encode(
            texts,
            batch_size=32,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=False,
        )
        return normalize_vectors(np.asarray(raw_vectors, dtype=np.float32))

    def _load_cached_vectors(self) -> dict[tuple[int, str], np.ndarray]:
        """Load existing vectors keyed by (chunk_id, content_hash) to avoid re-embedding unchanged chunks."""
        if not (self.index_path.exists() and self.meta_path.exists()):
            return {}
        try:
            payload = json.loads(self.meta_path.read_text(encoding="utf-8"))
            if payload.get("model_name") != self.model_name:
                return {}
            items = payload.get("items", [])
            raw_bytes = self.index_path.read_bytes()
            if not raw_bytes or not items:
                return {}
            existing_index = faiss.deserialize_index(np.frombuffer(raw_bytes, dtype=np.uint8))
            if existing_index.ntotal != len(items):
                return {}
            vectors = existing_index.reconstruct_n(0, existing_index.ntotal)
            cached: dict[tuple[int, str], np.ndarray] = {}
            for pos, item in enumerate(items):
                key = (int(item["chunk_id"]), str(item.get("content_hash", "")))
                cached[key] = np.asarray(vectors[pos], dtype=np.float32)
            return cached
        except Exception:
            return {}

    def build_faiss_index(self, db: Session, force_rebuild: bool = False) -> int:
        """Build or refresh the FAISS IndexFlatIP and chunk metadata from SQLite."""
        stmt = (
            select(Chunk)
            .options(joinedload(Chunk.section).joinedload(Section.document))
            .order_by(Chunk.id)
        )
        chunks = list(db.scalars(stmt).all())

        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        self.meta_path.parent.mkdir(parents=True, exist_ok=True)

        if not chunks:
            self._index = None
            self._metadata = []
            if self.index_path.exists():
                self.index_path.unlink()
            self.meta_path.write_text(
                json.dumps({"model_name": self.model_name, "dimension": 0, "items": []}, indent=2),
                encoding="utf-8",
            )
            return 0

        cached_vectors = {} if force_rebuild else self._load_cached_vectors()
        metadata_items: list[dict[str, Any]] = []
        embedding_inputs: list[str] = []
        ordered_keys: list[tuple[int, str]] = []
        missing_positions: list[int] = []
        missing_texts: list[str] = []

        for pos, chunk in enumerate(chunks):
            section = chunk.section
            document = section.document
            embed_text = format_chunk_for_embedding(
                document_title=document.title,
                document_type=document.document_type,
                section_number=section.section_number,
                heading=section.heading,
                chunk_content=chunk.content,
            )
            c_hash = _hash_text(embed_text)
            key = (chunk.id, c_hash)
            ordered_keys.append(key)
            embedding_inputs.append(embed_text)

            metadata_items.append(
                {
                    "chunk_id": chunk.id,
                    "section_id": section.id,
                    "document_id": document.id,
                    "document_title": document.title,
                    "document_type": document.document_type,
                    "section_number": section.section_number,
                    "heading": section.heading,
                    "chunk_index": chunk.chunk_index,
                    "chunk_content": chunk.content,
                    "full_text": section.full_text,
                    "page_number": section.page_number,
                    "source_location": section.source_location,
                    "content_hash": c_hash,
                }
            )
            if key not in cached_vectors:
                missing_positions.append(pos)
                missing_texts.append(embed_text)

        if missing_texts:
            new_vectors = self._encode_texts(missing_texts)
            for idx, pos in enumerate(missing_positions):
                cached_vectors[ordered_keys[pos]] = new_vectors[idx]

        matrix = np.vstack([cached_vectors[key] for key in ordered_keys])
        matrix = normalize_vectors(matrix)
        dimension = int(matrix.shape[1])

        index = faiss.IndexFlatIP(dimension)
        index.add(matrix)

        serialized = faiss.serialize_index(index)
        self.index_path.write_bytes(serialized.tobytes())
        self.meta_path.write_text(
            json.dumps(
                {
                    "model_name": self.model_name,
                    "dimension": dimension,
                    "items": metadata_items,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        self._index = index
        self._metadata = metadata_items
        return len(metadata_items)

    def load_index(self) -> bool:
        """Load persisted FAISS index and chunk metadata into memory if available."""
        if not (self.index_path.exists() and self.meta_path.exists()):
            self._index = None
            self._metadata = []
            return False

        try:
            payload = json.loads(self.meta_path.read_text(encoding="utf-8"))
            items = payload.get("items", [])
            if not items:
                self._index = None
                self._metadata = []
                return False
            raw_bytes = self.index_path.read_bytes()
            if not raw_bytes:
                self._index = None
                self._metadata = []
                return False
            index = faiss.deserialize_index(np.frombuffer(raw_bytes, dtype=np.uint8))
            if index.ntotal != len(items):
                self._index = None
                self._metadata = []
                return False
            self._index = index
            self._metadata = items
            return True
        except Exception:
            self._index = None
            self._metadata = []
            return False

    def search(
        self,
        query: str,
        document_id: int | None = None,
        limit: int = 10,
    ) -> list[SemanticSearchResult]:
        """Perform normalized cosine similarity search over indexed legal chunks."""
        cleaned_query = " ".join(query.split()).strip()
        if not cleaned_query or limit <= 0:
            return []

        if self._index is None or not self._metadata:
            if not self.load_index():
                return []

        assert self._index is not None
        if self._index.ntotal == 0:
            return []

        query_vec = self._encode_texts([cleaned_query])
        if query_vec.size == 0:
            return []

        # Search full index when filtering by document_id so smaller documents never drop valid hits
        search_k = self._index.ntotal if document_id is not None else min(limit, self._index.ntotal)
        scores, indices = self._index.search(query_vec, search_k)

        results: list[SemanticSearchResult] = []
        for raw_score, raw_idx in zip(scores[0], indices[0]):
            if raw_idx < 0 or raw_idx >= len(self._metadata):
                continue
            meta = self._metadata[int(raw_idx)]
            if document_id is not None and int(meta["document_id"]) != document_id:
                continue
            results.append(
                SemanticSearchResult(
                    chunk_id=int(meta["chunk_id"]),
                    section_id=int(meta["section_id"]),
                    document_id=int(meta["document_id"]),
                    document_title=str(meta["document_title"]),
                    document_type=str(meta["document_type"]),
                    section_number=str(meta["section_number"]),
                    heading=str(meta["heading"]),
                    chunk_content=str(meta["chunk_content"]),
                    full_text=str(meta["full_text"]),
                    page_number=meta["page_number"],
                    source_location=str(meta["source_location"]),
                    score=float(raw_score),
                )
            )
            if len(results) >= limit:
                break

        return results
