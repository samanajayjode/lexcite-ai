"""Tests for local SentenceTransformer + FAISS semantic retrieval."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import create_db_engine, get_session, init_db  # noqa: E402
from app.models import Chunk, Document, Section  # noqa: E402
from app.services.semantic_search_service import (  # noqa: E402
    SemanticSearchService,
    normalize_vectors,
)


class _DeterministicTestEncoder:
    """Lightweight offline encoder mapping domain concepts to orthogonal dimensions."""

    _TOPICS = [
        ("cyber", "virus", "contaminant", "damage", "computer", "hack", "unauthorized", "unauthorised"),
        ("consent", "affirmative", "withdraw", "principal", "notice"),
        ("safeguard", "security", "encryption", "breach", "protect", "masking"),
        ("grievance", "appeal", "committee", "intermediary", "complaint"),
    ]

    def __init__(self) -> None:
        self.encode_calls: int = 0
        self.encoded_count: int = 0

    def encode(
        self,
        sentences: list[str],
        batch_size: int = 32,
        show_progress_bar: bool = False,
        convert_to_numpy: bool = True,
        normalize_embeddings: bool = False,
    ) -> np.ndarray:
        self.encode_calls += 1
        self.encoded_count += len(sentences)
        rows: list[list[float]] = []
        for text in sentences:
            lower = text.lower()
            vec = [0.05] * len(self._TOPICS)
            for idx, keywords in enumerate(self._TOPICS):
                hits = sum(1 for kw in keywords if kw in lower)
                vec[idx] += float(hits) * 2.0
            rows.append(vec)
        arr = np.asarray(rows, dtype=np.float32)
        if normalize_embeddings:
            return normalize_vectors(arr)
        return arr


def _seed_semantic_db(tmp_path: Path, populate: bool = True) -> sessionmaker:
    db_path = tmp_path / "test_semantic.db"
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    if populate:
        with get_session(factory) as db:
            doc1 = Document(
                title="Information Technology Act, 2000",
                document_type="Act",
                source_url="https://www.meity.gov.in/it-act",
                authority="MeitY",
                publication_date="2000-06-09",
                version="Act No. 21 of 2000",
                file_path="data/raw/it_act_2000.pdf",
                checksum="1" * 64,
                processing_status="completed",
            )
            doc2 = Document(
                title="Digital Personal Data Protection Rules, 2025",
                document_type="Rules",
                source_url="https://www.meity.gov.in/dpdp-rules",
                authority="MeitY",
                publication_date="2025-11-13",
                version="G.S.R. 846(E)",
                file_path="data/raw/dpdp_rules_2025.pdf",
                checksum="2" * 64,
                processing_status="completed",
            )
            db.add_all([doc1, doc2])
            db.flush()

            sec43 = Section(
                document_id=doc1.id,
                section_number="43",
                heading="Penalty for damage to computer, computer system, etc",
                full_text=(
                    "43. Penalty for damage to computer, computer system, etc.\n"
                    "If any person introduces any computer contaminant or virus and damages a computer system."
                ),
                page_number=15,
                source_location="PDF pp. 15-16",
            )
            sec6_rule = Section(
                document_id=doc2.id,
                section_number="6",
                heading="Reasonable security safeguards",
                full_text=(
                    "6. Reasonable security safeguards.—A Data Fiduciary shall protect personal data "
                    "through encryption, masking, and access safeguards to prevent personal data breach."
                ),
                page_number=26,
                source_location="PDF p. 26",
            )
            sec3_rule = Section(
                document_id=doc2.id,
                section_number="3",
                heading="Notice and consent",
                full_text="3. Notice given by Data Fiduciary enabling Data Principal to give affirmative consent.",
                page_number=24,
                source_location="PDF pp. 24-25",
            )
            db.add_all([sec43, sec6_rule, sec3_rule])
            db.flush()

            db.add_all(
                [
                    Chunk(
                        section_id=sec43.id,
                        chunk_index=0,
                        content=sec43.full_text,
                        token_count=24,
                    ),
                    Chunk(
                        section_id=sec6_rule.id,
                        chunk_index=0,
                        content=sec6_rule.full_text,
                        token_count=22,
                    ),
                    Chunk(
                        section_id=sec3_rule.id,
                        chunk_index=0,
                        content=sec3_rule.full_text,
                        token_count=15,
                    ),
                ]
            )
    return factory


def test_vector_normalization() -> None:
    """Verify L2 normalization yields unit vectors and zero-vector safety."""
    raw = np.array([[3.0, 4.0], [0.0, 0.0]], dtype=np.float32)
    normed = normalize_vectors(raw)
    assert np.isclose(np.linalg.norm(normed[0]), 1.0, atol=1e-6)
    assert np.allclose(normed[0], [0.6, 0.8], atol=1e-6)
    assert np.allclose(normed[1], [0.0, 0.0])


def test_faiss_index_build_persistence_and_reload(tmp_path: Path) -> None:
    """Verify FAISS IndexFlatIP builds, persists to disk, and reloads in a fresh service."""
    factory = _seed_semantic_db(tmp_path, populate=True)
    index_path = tmp_path / "chunks.faiss"
    meta_path = tmp_path / "chunks_meta.json"
    encoder = _DeterministicTestEncoder()

    svc = SemanticSearchService(index_path=index_path, meta_path=meta_path, encoder=encoder)
    with get_session(factory) as db:
        count = svc.build_faiss_index(db)
        assert count == 3
        assert index_path.exists()
        assert meta_path.exists()

    meta_payload = json.loads(meta_path.read_text(encoding="utf-8"))
    assert len(meta_payload["items"]) == 3
    assert meta_payload["dimension"] == 4

    # Fresh service instance must load persisted index without rebuilding
    reloaded = SemanticSearchService(index_path=index_path, meta_path=meta_path, encoder=encoder)
    assert reloaded.load_index() is True
    hits = reloaded.search("encryption safeguards to prevent breach", limit=3)
    assert len(hits) == 3
    assert hits[0].section_number == "6"
    assert hits[0].document_title == "Digital Personal Data Protection Rules, 2025"
    assert "encryption, masking" in hits[0].full_text
    assert hits[0].score >= hits[1].score >= hits[2].score


def test_semantic_ranking_document_filter_and_empty_queries(tmp_path: Path) -> None:
    """Verify semantic ranking, document_id filtering, and empty query handling."""
    factory = _seed_semantic_db(tmp_path, populate=True)
    encoder = _DeterministicTestEncoder()
    svc = SemanticSearchService(
        index_path=tmp_path / "chunks.faiss",
        meta_path=tmp_path / "chunks_meta.json",
        encoder=encoder,
    )

    with get_session(factory) as db:
        svc.build_faiss_index(db)

    assert svc.search("") == []
    assert svc.search("   ") == []

    cyber_hits = svc.search("unauthorized cyber attack with computer virus")
    assert cyber_hits[0].section_number == "43"
    assert cyber_hits[0].document_id == 1

    filtered = svc.search("unauthorized computer virus", document_id=2)
    assert len(filtered) == 2
    assert all(hit.document_id == 2 for hit in filtered)


def test_rebuild_avoids_duplicate_vectors_and_reuses_unchanged_embeddings(tmp_path: Path) -> None:
    """Verify rebuilding preserves exact count and skips re-encoding unchanged chunks."""
    factory = _seed_semantic_db(tmp_path, populate=True)
    encoder = _DeterministicTestEncoder()
    svc = SemanticSearchService(
        index_path=tmp_path / "chunks.faiss",
        meta_path=tmp_path / "chunks_meta.json",
        encoder=encoder,
    )

    with get_session(factory) as db:
        assert svc.build_faiss_index(db) == 3
        first_calls = encoder.encode_calls
        first_count = encoder.encoded_count
        assert first_calls == 1
        assert first_count == 3

        # Rebuilding without chunk changes should reuse cached vectors (0 new encode calls)
        assert svc.build_faiss_index(db) == 3
        assert encoder.encode_calls == first_calls
        assert encoder.encoded_count == first_count


def test_empty_corpus_and_missing_index_handling(tmp_path: Path) -> None:
    """Verify graceful empty results when index files are missing or corpus has 0 chunks."""
    missing_svc = SemanticSearchService(
        index_path=tmp_path / "missing.faiss",
        meta_path=tmp_path / "missing_meta.json",
        encoder=_DeterministicTestEncoder(),
    )
    assert missing_svc.search("data protection") == []

    empty_factory = _seed_semantic_db(tmp_path / "empty", populate=False)
    empty_svc = SemanticSearchService(
        index_path=tmp_path / "empty.faiss",
        meta_path=tmp_path / "empty_meta.json",
        encoder=_DeterministicTestEncoder(),
    )
    with get_session(empty_factory) as db:
        assert empty_svc.build_faiss_index(db) == 0
    assert empty_svc.search("consent") == []


def test_real_sentence_transformer_model_lazy_load() -> None:
    """Verify lazy loading of the real sentence-transformers/all-MiniLM-L6-v2 model."""
    svc = SemanticSearchService()
    assert svc._encoder is None
    encoder = svc.get_encoder()
    assert svc._encoder is encoder
    vecs = svc._encode_texts(["penalty for computer virus damage"])
    assert vecs.shape == (1, 384)
    assert np.isclose(np.linalg.norm(vecs[0]), 1.0, atol=1e-5)
