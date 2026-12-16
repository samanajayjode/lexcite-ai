"""Document acquisition, verification, and corpus ingestion services."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import httpx2 as httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Chunk, Document, Section
from app.parser import LegalDocumentParser, ParseResult, ParsingSummary, StrategyName
from app.services.keyword_search_service import KeywordSearchService


@dataclass(frozen=True)
class OfficialSourceSpec:
    """Verified official source specification for a legal corpus document."""

    key: str
    filename: str
    title: str
    document_type: str
    source_url: str
    authority: str
    publication_date: str | None
    version: str
    strategy: StrategyName


OFFICIAL_CORPUS_SOURCES: list[OfficialSourceSpec] = [
    OfficialSourceSpec(
        key="it_act_2000",
        filename="it_act_2000.pdf",
        title="Information Technology Act, 2000 (Original Enactment, Act No. 21 of 2000)",
        document_type="Act",
        source_url="https://www.meity.gov.in/static/uploads/2024/02/itbill2000.pdf",
        authority="Ministry of Electronics and Information Technology (MeitY) / Legislative Department, Government of India",
        publication_date="2000-06-09",
        version=(
            "HISTORICAL ORIGINAL ENACTMENT ONLY (Act No. 21 of 2000, assented 9 June 2000, commenced 17 October 2000 "
            "vide G.S.R. 788(E)) — NOT current consolidated law. Post-2008 amendments (IT (Amendment) Act, 2008 is a "
            "scanned image PDF and is NOT searchable/unparsed) and Jan Vishwas (Amendment of Provisions) Act, 2023 "
            "(Serial 32, effective 30.11.2023) are stored separately and must NOT be represented as consolidated law. "
            "India Code consolidated PDF (https://www.indiacode.nic.in/bitstream/123456789/1999/3/A2000-21.pdf) failed "
            "TLS handshake (TLSV1_UNRECOGNIZED_NAME / SEC_E_ILLEGAL_MESSAGE)."
        ),
        strategy="it_act",
    ),
    OfficialSourceSpec(
        key="dpdp_act_2023",
        filename="dpdp_act_2023.pdf",
        title="Digital Personal Data Protection Act, 2023",
        document_type="Act",
        source_url="https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf",
        authority="Ministry of Electronics and Information Technology (MeitY) / Gazette of India",
        publication_date="2023-08-11",
        version=(
            "Act No. 22 of 2023 (11 August 2023). Phased commencement per G.S.R. 843(E) dated 13 November 2025: "
            "Secs 1(2), 2, 18-26, 35, 38-43, 44(1)&(3) in force 13.11.2025; Secs 6(9), 27(1)(d) in force 13.11.2026; "
            "Secs 3-5, 6(1)-(8)&(10), 7-17, 27 (except (1)(d)), 28-34, 36, 37, and Sec 44(2) (omitting IT Act Sec 43A) "
            "NOT IN FORCE until 13 May 2027."
        ),
        strategy="dpdp_act",
    ),
    OfficialSourceSpec(
        key="it_rules_2021",
        filename="it_rules_2021_updated_2026_02_26.pdf",
        title="Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021",
        document_type="Rules",
        source_url="https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf",
        authority="Ministry of Electronics and Information Technology (MeitY), Government of India",
        publication_date="2021-02-25",
        version=(
            "Consolidated official text updated 10.02.2026 (G.S.R. 120(E), effective 20.02.2026) incorporating "
            "Corrigendum G.S.R. 148(E) dated 26.02.2026. Original pre-corrigendum 10.02.2026 PDF preserved in data/raw/ "
            "and G.S.R. 148(E) stored separately."
        ),
        strategy="it_rules",
    ),
    OfficialSourceSpec(
        key="dpdp_rules_2025",
        filename="dpdp_rules_2025.pdf",
        title="Digital Personal Data Protection Rules, 2025",
        document_type="Rules",
        source_url="https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf",
        authority="Ministry of Electronics and Information Technology (MeitY) / Gazette of India (G.S.R. 846(E))",
        publication_date="2025-11-13",
        version=(
            "G.S.R. 846(E) notified 13 November 2025. Staggered commencement per Rule 1: Rules 1, 2, 17-21 in force "
            "13.11.2025; Rule 4 in force 13.11.2026; Rules 3, 5-16, 22-23 NOT IN FORCE until 13 May 2027."
        ),
        strategy="dpdp_rules",
    ),
    OfficialSourceSpec(
        key="it_rules_corrigendum_2026_02_26",
        filename="it_rules_corrigendum_2026_02_26.pdf",
        title="IT Rules Amendment 2026 Corrigendum (G.S.R. 148(E))",
        document_type="Corrigendum",
        source_url="https://www.meity.gov.in/static/uploads/2026/03/20c30107195f68865104dd4e16176f4d.pdf",
        authority="Ministry of Electronics and Information Technology (MeitY) / Gazette of India",
        publication_date="2026-02-26",
        version="G.S.R. 148(E) dated 26.02.2026 correcting G.S.R. 120(E) dated 10.02.2026 (BNS + BNSS cross-references).",
        strategy="gazette_notice",
    ),
    OfficialSourceSpec(
        key="it_act_2000_commencement",
        filename="it_act_2000_commencement_notification.pdf",
        title="IT Act, 2000 Commencement Notification (G.S.R. 788(E))",
        document_type="Notification",
        source_url="https://www.meity.gov.in/static/uploads/2024/03/Notification-of-IT-Act2000.pdf",
        authority="Ministry of Information Technology, Government of India",
        publication_date="2000-10-17",
        version="G.S.R. 788(E) appointing 17 October 2000 as commencement date of IT Act, 2000.",
        strategy="gazette_notice",
    ),
    OfficialSourceSpec(
        key="it_amendment_act_2008",
        filename="it_amendment_act_2008.pdf",
        title="Information Technology (Amendment) Act, 2008 (Act No. 10 of 2009)",
        document_type="Amendment",
        source_url="https://www.meity.gov.in/static/uploads/2024/03/IT_amendment_act2008-1_0.pdf",
        authority="Ministry of Electronics and Information Technology (MeitY) / Gazette of India",
        publication_date="2009-02-05",
        version=(
            "Act No. 10 of 2009 (assented 5 Feb 2009; effective 27 Oct 2009). LIMITATION: Official MeitY PDF is a "
            "scanned image-only document without an embedded text layer — NOT searchable on Day 1 (0 parsed sections; "
            "OCR excluded) and must not be represented as consolidated IT Act text."
        ),
        strategy="gazette_notice",
    ),
    OfficialSourceSpec(
        key="it_act_first_schedule_2022",
        filename="it_act_first_schedule_amendment_2022.pdf",
        title="IT Act First Schedule Amendment Notification (S.O. 4720(E))",
        document_type="Amendment",
        source_url="https://www.meity.gov.in/static/uploads/2024/03/239378-Gazette-Notification-No.-S.O.-4720E-dt.-26.09.2022-for-First-Schedule-amendment-under-IT-Act-2000-published-on-06.10.2022.pdf",
        authority="Ministry of Electronics and Information Technology (MeitY) / Gazette of India",
        publication_date="2022-09-26",
        version="S.O. 4720(E) dated 26.09.2022 (published 04.10.2022 / 06.10.2022) amending First Schedule of IT Act, 2000.",
        strategy="gazette_notice",
    ),
    OfficialSourceSpec(
        key="jan_vishwas_it_act_2023",
        filename="jan_vishwas_act_2023.pdf",
        title="Jan Vishwas (Amendment of Provisions) Act, 2023 — IT Act Amendments (Serial 32)",
        document_type="Amendment",
        source_url="https://egazette.gov.in/WriteReadData/2023/248047.pdf",
        authority="Gazette of India / Ministry of Law and Justice",
        publication_date="2023-08-11",
        version=(
            "Act No. 18 of 2023, Serial No. 32 amending IT Act Secs 33(2), 44, 45, 46, 66A, 67C, 68, 69B, 70B, 72, 72A; "
            "effective 30.11.2023 vide S.O. 4745(E). Separate amending instrument — NOT consolidated into it_act_2000.pdf."
        ),
        strategy="jan_vishwas_it_act",
    ),
    OfficialSourceSpec(
        key="jan_vishwas_it_act_commencement",
        filename="jan_vishwas_it_act_commencement_2023.pdf",
        title="Jan Vishwas Act, 2023 — IT Act Commencement Notification (S.O. 4745(E))",
        document_type="Notification",
        source_url="https://egazette.gov.in/WriteReadData/2023/249809.pdf",
        authority="Ministry of Electronics and Information Technology (MeitY) / Gazette of India",
        publication_date="2023-10-31",
        version="S.O. 4745(E) dated 31.10.2023 appointing 30 November 2023 for Serial 32 IT Act amendments.",
        strategy="gazette_notice",
    ),
    OfficialSourceSpec(
        key="dpdp_act_commencement_2025",
        filename="dpdp_act_2023_commencement_2025_11_13.pdf",
        title="DPDP Act, 2023 Commencement Notification (G.S.R. 843(E))",
        document_type="Notification",
        source_url="https://www.meity.gov.in/static/uploads/2025/11/c56ceae6c383460ca69577428d36828b.pdf",
        authority="Ministry of Electronics and Information Technology (MeitY) / Gazette of India",
        publication_date="2025-11-13",
        version="G.S.R. 843(E) dated 13.11.2025 setting phased commencement dates (13.11.2025, 13.11.2026, 13.05.2027).",
        strategy="gazette_notice",
    ),
    OfficialSourceSpec(
        key="dpdp_rules_corrigendum_2025",
        filename="dpdp_rules_corrigendum_2025_12_10.pdf",
        title="DPDP Rules, 2025 Corrigendum (G.S.R. 892(E))",
        document_type="Corrigendum",
        source_url="https://www.meity.gov.in/static/uploads/2025/12/3c7ebbae0e5456f493f486e6845df86b.pdf",
        authority="Ministry of Electronics and Information Technology (MeitY) / Gazette of India",
        publication_date="2025-12-10",
        version=(
            "Official Document No. G.S.R. 892(E), Gazette date 10 December 2025 (published 11-12 Dec 2025). "
            "Corrects clerical text in DPDP Rules, 2025 (G.S.R. 846(E)) on pp. 24, 29, 32, 34, and 38; preserved separately."
        ),
        strategy="gazette_notice",
    ),
    OfficialSourceSpec(
        key="dpdp_removal_of_difficulties_2026",
        filename="dpdp_removal_of_difficulties_order_2026_10_05.pdf",
        title="Digital Personal Data Protection (Removal of Difficulties) Order, 2026 (S.O. 5458(E))",
        document_type="Order",
        source_url="https://www.meity.gov.in/static/uploads/2026/10/daf495a7b5798a3dfa72a944b51fc176.pdf",
        authority="Ministry of Electronics and Information Technology (MeitY) / Gazette of India",
        publication_date="2026-10-05",
        version=(
            "Official Document No. S.O. 5458(E), Gazette date 5 October 2026 (issued under DPDP Act Sec 43(1); effective on "
            "Gazette publication). Modifies textual wording in DPDP Act Sec 9(1) and Sec 10(2)(c)(ii); preserved separately."
        ),
        strategy="gazette_notice",
    ),
]


def compute_sha256(file_path: Path) -> str:
    """Compute hex SHA-256 checksum for a local file without modifying it."""
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def estimate_token_count(text: str) -> int:
    """Estimate token count deterministically using whitespace/word boundaries."""
    return len(re.findall(r"\S+", text))


def chunk_section_text(full_text: str, max_words: int = 220) -> list[str]:
    """Split long sections into deterministic paragraph-aware chunks."""
    paragraphs = [p.strip() for p in full_text.splitlines() if p.strip()]
    if not paragraphs:
        return [full_text.strip()] if full_text.strip() else []

    chunks: list[str] = []
    current_parts: list[str] = []
    current_words = 0

    for para in paragraphs:
        para_words = estimate_token_count(para)
        if current_parts and current_words + para_words > max_words:
            chunks.append("\n".join(current_parts))
            current_parts = [para]
            current_words = para_words
        else:
            current_parts.append(para)
            current_words += para_words

    if current_parts:
        chunks.append("\n".join(current_parts))
    return chunks


def download_official_document(
    spec: OfficialSourceSpec,
    raw_dir: Path,
    force: bool = False,
) -> tuple[Path | None, datetime | None, str | None]:
    """Download an official source into raw_dir unless already present locally."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    dest = raw_dir / spec.filename

    if dest.exists() and dest.stat().st_size > 0 and not force:
        mtime = datetime.fromtimestamp(dest.stat().st_mtime, tz=timezone.utc)
        return dest, mtime, None

    headers = {"User-Agent": "LexCiteAI/0.1 (Legal Research Corpus Importer)"}
    try:
        with httpx.Client(headers=headers, timeout=30.0, follow_redirects=True) as client:
            response = client.get(spec.source_url)
            if response.status_code != 200:
                return None, None, f"HTTP {response.status_code} from {spec.source_url}"
            content_type = response.headers.get("content-type", "").lower()
            is_pdf = "pdf" in content_type or response.content[:4] == b"%PDF"
            is_html = "html" in content_type
            if not (is_pdf or is_html):
                return None, None, f"Unexpected content-type '{content_type}' from {spec.source_url}"
            dest.write_bytes(response.content)
            return dest, datetime.now(timezone.utc), None
    except Exception as exc:
        return None, None, f"Download error for {spec.source_url}: {exc}"


class DocumentService:
    """Service layer for storing, querying, and ingesting legal documents."""

    def __init__(
        self,
        parser: LegalDocumentParser | None = None,
        keyword_service: KeywordSearchService | None = None,
    ) -> None:
        self.parser = parser or LegalDocumentParser()
        self.keyword_service = keyword_service or KeywordSearchService()

    def list_documents(self, db: Session) -> list[Document]:
        """Return all stored documents ordered by ID."""
        stmt = select(Document).order_by(Document.id)
        return list(db.scalars(stmt).all())

    def get_document_by_id(self, db: Session, document_id: int) -> Document | None:
        """Fetch a single document by primary key."""
        return db.get(Document, document_id)

    def ingest_file(
        self,
        db: Session,
        file_path: Path,
        title: str,
        document_type: str,
        source_url: str,
        authority: str,
        publication_date: str | None = None,
        version: str | None = None,
        download_date: datetime | None = None,
        strategy: StrategyName = "auto",
    ) -> tuple[Document, ParseResult, bool]:
        """Parse and store a legal document idempotently by checksum/file path.

        Returns (document, parse_result, created_new).
        """
        checksum = compute_sha256(file_path)
        stored_path = self._relative_or_abs_path(file_path)

        existing = db.scalar(
            select(Document).where((Document.checksum == checksum) | (Document.file_path == stored_path))
        )
        parse_result = self.parser.parse_file(
            file_path=file_path,
            document_identifier=title,
            strategy=strategy,
        )

        if existing is not None:
            # If the same file is already ingested with sections, keep idempotent
            if existing.sections and existing.checksum == checksum:
                return existing, parse_result, False
            existing.title = title
            existing.document_type = document_type
            existing.source_url = source_url
            existing.authority = authority
            existing.publication_date = publication_date
            existing.version = version
            existing.download_date = download_date or existing.download_date
            existing.file_path = stored_path
            existing.checksum = checksum
            existing.sections.clear()
            db.flush()
            document = existing
            created_new = False
        else:
            document = Document(
                title=title,
                document_type=document_type,
                source_url=source_url,
                authority=authority,
                publication_date=publication_date,
                version=version,
                download_date=download_date or datetime.now(timezone.utc),
                file_path=stored_path,
                checksum=checksum,
                processing_status="processing",
            )
            db.add(document)
            db.flush()
            created_new = True

        for parsed in parse_result.sections:
            section = Section(
                document_id=document.id,
                section_number=parsed.section_number,
                heading=parsed.heading,
                full_text=parsed.full_text,
                page_number=parsed.page_number,
                source_location=parsed.source_location,
            )
            db.add(section)
            db.flush()

            for idx, chunk_text in enumerate(chunk_section_text(parsed.full_text)):
                db.add(
                    Chunk(
                        section_id=section.id,
                        chunk_index=idx,
                        content=chunk_text,
                        token_count=estimate_token_count(chunk_text),
                    )
                )

        if parse_result.sections and not parse_result.summary.failed_or_unrecognized_sections:
            document.processing_status = "completed"
        elif parse_result.sections:
            document.processing_status = "completed_with_warnings"
        elif any("image-only" in w.lower() for w in parse_result.summary.warnings):
            document.processing_status = "image_only_unparsed"
        else:
            document.processing_status = "failed"

        db.flush()
        self.keyword_service.sync_document(db, document.id)
        return document, parse_result, created_new

    def import_official_corpus(
        self,
        db: Session,
        raw_dir: Path | None = None,
        processed_dir: Path | None = None,
        sources: Iterable[OfficialSourceSpec] | None = None,
        force_download: bool = False,
    ) -> dict[str, object]:
        """Download (if needed), parse, and ingest all configured official documents."""
        target_raw = raw_dir or settings.raw_data_dir
        target_processed = processed_dir or settings.processed_data_dir
        target_processed.mkdir(parents=True, exist_ok=True)

        report_items: list[dict[str, object]] = []
        errors: list[str] = []

        for spec in sources or OFFICIAL_CORPUS_SOURCES:
            local_file, dl_date, dl_error = download_official_document(spec, target_raw, force=force_download)
            if dl_error or local_file is None:
                errors.append(f"{spec.title}: {dl_error}")
                report_items.append(
                    {
                        "key": spec.key,
                        "title": spec.title,
                        "source_url": spec.source_url,
                        "status": "download_failed",
                        "error": dl_error,
                    }
                )
                continue

            document, parse_result, created_new = self.ingest_file(
                db=db,
                file_path=local_file,
                title=spec.title,
                document_type=spec.document_type,
                source_url=spec.source_url,
                authority=spec.authority,
                publication_date=spec.publication_date,
                version=spec.version,
                download_date=dl_date,
                strategy=spec.strategy,
            )
            summary: ParsingSummary = parse_result.summary
            report_items.append(
                {
                    "key": spec.key,
                    "document_id": document.id,
                    "title": document.title,
                    "checksum": document.checksum,
                    "processing_status": document.processing_status,
                    "created_new": created_new,
                    "summary": asdict(summary),
                }
            )

        report = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "documents": report_items,
            "errors": errors,
        }
        (target_processed / "import_report.json").write_text(
            json.dumps(report, indent=2),
            encoding="utf-8",
        )
        return report

    @staticmethod
    def _relative_or_abs_path(file_path: Path) -> str:
        try:
            return file_path.resolve().relative_to(settings.base_dir.resolve()).as_posix()
        except ValueError:
            return file_path.resolve().as_posix()
