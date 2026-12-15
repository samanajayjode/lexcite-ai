"""Tests for hybrid FTS5 + FAISS retrieval, deduplication, and ranking."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import create_db_engine, get_session, init_db  # noqa: E402
from app.models import Chunk, Document, Section  # noqa: E402
from app.services.keyword_search_service import KeywordSearchService  # noqa: E402
from app.services.retrieval_service import HybridRetrievalService  # noqa: E402
from app.services.semantic_search_service import SemanticSearchService, normalize_vectors  # noqa: E402


class _HybridTestEncoder:
    """Offline deterministic encoder with distinct semantic concept axes."""

    _AXES = [
        ("cyber", "virus", "contaminant", "damage", "computer", "compensation"),
        ("safeguard", "security", "encryption", "breach", "protect", "masking"),
        ("consent", "affirmative", "withdraw", "principal", "notice"),
        ("child", "verifiable", "parent", "minor", "tracking"),
    ]

    def encode(
        self,
        sentences: list[str],
        batch_size: int = 32,
        show_progress_bar: bool = False,
        convert_to_numpy: bool = True,
        normalize_embeddings: bool = False,
    ) -> np.ndarray:
        rows: list[list[float]] = []
        for text in sentences:
            lower = text.lower()
            vec = [0.02] * len(self._AXES)
            for idx, keywords in enumerate(self._AXES):
                hits = sum(1 for kw in keywords if kw in lower)
                vec[idx] += float(hits) * 2.0
            rows.append(vec)
        arr = np.asarray(rows, dtype=np.float32)
        return normalize_vectors(arr) if normalize_embeddings else arr


def _seed_hybrid_corpus(tmp_path: Path, populate: bool = True) -> sessionmaker:
    db_path = tmp_path / "test_hybrid.db"
    engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    if populate:
        with get_session(factory) as db:
            it_act = Document(
                title="Information Technology Act, 2000",
                document_type="Act",
                source_url="https://www.meity.gov.in/it-act",
                authority="MeitY",
                publication_date="2000-06-09",
                version="Act No. 21 of 2000",
                file_path="data/raw/it_act_2000.pdf",
                checksum="a" * 64,
                processing_status="completed",
            )
            dpdp_rules = Document(
                title="Digital Personal Data Protection Rules, 2025",
                document_type="Rules",
                source_url="https://www.meity.gov.in/dpdp-rules",
                authority="MeitY",
                publication_date="2025-11-13",
                version="G.S.R. 846(E)",
                file_path="data/raw/dpdp_rules_2025.pdf",
                checksum="b" * 64,
                processing_status="completed",
            )
            db.add_all([it_act, dpdp_rules])
            db.flush()

            # Multi-chunk Section 43 to verify chunk-to-section deduplication and best chunk selection
            sec43 = Section(
                document_id=it_act.id,
                section_number="43",
                heading="Penalty for damage to computer, computer system, etc",
                full_text=(
                    "43. Penalty for damage to computer, computer system, etc.\n"
                    "(1) Introductory clause regarding unauthorised access.\n"
                    "(c) Introduces any computer contaminant or virus and causes damage to computer system."
                ),
                page_number=15,
                source_location="PDF pp. 15-16",
            )
            rule6 = Section(
                document_id=dpdp_rules.id,
                section_number="6",
                heading="Reasonable security safeguards",
                full_text=(
                    "6. Reasonable security safeguards.—A Data Fiduciary shall protect personal data "
                    "through encryption, masking, and security controls to prevent personal data breach."
                ),
                page_number=26,
                source_location="PDF p. 26",
            )
            rule10 = Section(
                document_id=dpdp_rules.id,
                section_number="10",
                heading="Verifiable consent for processing of personal data of child",
                full_text=(
                    "10. Verifiable consent for processing of personal data of child.—Obtain verifiable "
                    "consent of parent before processing personal data of minor."
                ),
                page_number=27,
                source_location="PDF pp. 27-28",
            )
            db.add_all([sec43, rule6, rule10])
            db.flush()

            db.add_all(
                [
                    Chunk(
                        section_id=sec43.id,
                        chunk_index=0,
                        content="43. Penalty for damage to computer, computer system, etc. Introductory clause.",
                        token_count=12,
                    ),
                    Chunk(
                        section_id=sec43.id,
                        chunk_index=1,
                        content="(c) Introduces any computer contaminant or virus and causes cyber damage and compensation.",
                        token_count=14,
                    ),
                    Chunk(
                        section_id=rule6.id,
                        chunk_index=0,
                        content=rule6.full_text,
                        token_count=22,
                    ),
                    Chunk(
                        section_id=rule10.id,
                        chunk_index=0,
                        content=rule10.full_text,
                        token_count=20,
                    ),
                ]
            )
    return factory


def _build_services(
    tmp_path: Path,
    factory: sessionmaker,
    keyword_weight: float = 0.4,
    semantic_weight: float = 0.6,
    with_semantic: bool = True,
) -> HybridRetrievalService:
    kw_svc = KeywordSearchService()
    index_path = tmp_path / "chunks.faiss"
    meta_path = tmp_path / "chunks_meta.json"
    sem_svc = SemanticSearchService(
        index_path=index_path,
        meta_path=meta_path,
        encoder=_HybridTestEncoder(),
    )
    with get_session(factory) as db:
        kw_svc.build_fts_index(db)
        if with_semantic:
            sem_svc.build_faiss_index(db)
    return HybridRetrievalService(
        keyword_service=kw_svc,
        semantic_service=sem_svc,
        keyword_weight=keyword_weight,
        semantic_weight=semantic_weight,
    )


def test_hybrid_fusion_deduplication_and_weighted_score(tmp_path: Path) -> None:
    """Verify combined scoring formula, multi-chunk deduplication, and best-chunk selection."""
    factory = _seed_hybrid_corpus(tmp_path, populate=True)
    service = _build_services(tmp_path, factory, keyword_weight=0.4, semantic_weight=0.6)

    with get_session(factory) as db:
        results = service.retrieve(db, "computer virus cyber damage compensation", top_k=5)

    assert len(results) >= 1
    # Section 43 has 2 matching chunks and must appear exactly once
    sec43_hits = [r for r in results if r.section_number == "43"]
    assert len(sec43_hits) == 1

    top = results[0]
    assert top.section_number == "43"
    assert top.document_title == "Information Technology Act, 2000"
    assert "(c) Introduces any computer contaminant or virus" in top.best_chunk
    assert "(1) Introductory clause regarding unauthorised access." in top.full_text
    assert top.keyword_score > 0.0
    assert top.semantic_score > 0.0
    expected = (0.4 * top.keyword_score) + (0.6 * top.semantic_score)
    assert np.isclose(top.hybrid_score, expected, atol=1e-6)

    # Sorted descending by hybrid_score
    scores = [r.hybrid_score for r in results]
    assert scores == sorted(scores, reverse=True)


def test_configurable_weights_affect_ranking_score(tmp_path: Path) -> None:
    """Verify changing keyword_weight and semantic_weight updates hybrid_score accordingly."""
    factory = _seed_hybrid_corpus(tmp_path, populate=True)
    kw_heavy = _build_services(tmp_path, factory, keyword_weight=0.9, semantic_weight=0.1)
    sem_heavy = _build_services(tmp_path, factory, keyword_weight=0.1, semantic_weight=0.9)

    with get_session(factory) as db:
        r_kw = kw_heavy.retrieve(db, "encryption security safeguards", top_k=3)[0]
        r_sem = sem_heavy.retrieve(db, "encryption security safeguards", top_k=3)[0]

    assert r_kw.section_number == "6"
    assert r_sem.section_number == "6"
    assert np.isclose(r_kw.hybrid_score, 0.9 * r_kw.keyword_score + 0.1 * r_kw.semantic_score, atol=1e-6)
    assert np.isclose(r_sem.hybrid_score, 0.1 * r_sem.keyword_score + 0.9 * r_sem.semantic_score, atol=1e-6)
    assert not np.isclose(r_kw.hybrid_score, r_sem.hybrid_score)

    with pytest.raises(ValueError):
        HybridRetrievalService(keyword_weight=-0.1, semantic_weight=0.5)


def test_keyword_only_and_semantic_only_fallback(tmp_path: Path) -> None:
    """Verify hybrid retrieval still returns hits when only keyword or only semantic search succeeds."""
    factory = _seed_hybrid_corpus(tmp_path, populate=True)

    # Case 1: Missing FAISS index -> keyword-only results still returned
    kw_only_service = _build_services(tmp_path, factory, with_semantic=False)
    with get_session(factory) as db:
        kw_results = kw_only_service.retrieve(db, "reasonable security safeguards", top_k=3)
    assert len(kw_results) >= 1
    assert kw_results[0].section_number == "6"
    assert kw_results[0].keyword_score > 0.0
    assert kw_results[0].semantic_score == 0.0
    assert np.isclose(kw_results[0].hybrid_score, 0.4 * kw_results[0].keyword_score, atol=1e-6)

    # Case 2: Query with semantic concept match ("tracking" on child/minor axis) and zero FTS token match
    full_service = _build_services(tmp_path / "sem_only", factory, with_semantic=True)
    with get_session(factory) as db:
        sem_results = full_service.retrieve(db, "tracking", top_k=3)
    # "tracking" is on axis 3 ("child", "tracking") even though "tracking" isn't in Rule 10 text
    rule10_hits = [r for r in sem_results if r.section_number == "10"]
    assert len(rule10_hits) == 1
    assert rule10_hits[0].keyword_score == 0.0
    assert rule10_hits[0].semantic_score > 0.0
    assert np.isclose(rule10_hits[0].hybrid_score, 0.6 * rule10_hits[0].semantic_score, atol=1e-6)


def test_document_filtering_empty_corpus_and_intent_detection(tmp_path: Path) -> None:
    """Verify document_id filtering, intent detection, and empty corpus handling."""
    factory = _seed_hybrid_corpus(tmp_path, populate=True)
    service = _build_services(tmp_path, factory, with_semantic=True)

    with get_session(factory) as db:
        assert service.retrieve(db, "") == []
        assert service.retrieve(db, "   ") == []

        filtered = service.retrieve(db, "computer virus damage", document_id=2, top_k=5)
        assert all(item.document_id == 2 for item in filtered)

        # Document intent detection narrows to DPDP Rules, 2025 when named
        intent_hits = service.retrieve(db, "What does the DPDP Rules, 2025 say about security safeguards?", top_k=5)
        assert len(intent_hits) >= 1
        assert all(item.document_id == 2 for item in intent_hits)

    empty_factory = _seed_hybrid_corpus(tmp_path / "empty", populate=False)
    empty_svc = _build_services(tmp_path / "empty", empty_factory, with_semantic=True)
    with get_session(empty_factory) as db:
        assert empty_svc.retrieve(db, "consent") == []
