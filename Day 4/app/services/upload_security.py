"""Validation and path-traversal protection for uploaded statutory PDF documents."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.config import settings


_SAFE_STEM_RE = re.compile(r"[^A-Za-z0-9._-]+")
_PDF_MAGIC = b"%PDF-"


class UploadValidationError(ValueError):
    """Raised when an uploaded file fails extension, size, path, or signature validation."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        self.status_code = status_code
        super().__init__(message)


@dataclass(frozen=True)
class ValidatedUploadResult:
    """Details of a safely validated and persisted PDF upload."""

    sanitized_filename: str
    saved_path: Path
    size_bytes: int


def sanitize_pdf_filename(raw_filename: str | None) -> str:
    """Validate and sanitize an uploaded filename, blocking path traversal and unsafe extensions."""
    if not raw_filename or not raw_filename.strip():
        raise UploadValidationError("Filename cannot be empty.", status_code=400)

    cleaned = raw_filename.strip()
    if "\x00" in cleaned:
        raise UploadValidationError("Invalid null byte in filename.", status_code=400)
    if "/" in cleaned or "\\" in cleaned or ".." in cleaned:
        raise UploadValidationError("Invalid path characters or directory traversal detected in filename.", status_code=400)

    basename = Path(cleaned).name
    if basename.startswith("."):
        raise UploadValidationError("Hidden filenames are not permitted.", status_code=400)

    suffixes = [s.lower() for s in Path(basename).suffixes]
    if suffixes != [".pdf"]:
        raise UploadValidationError(
            "Only single-extension .pdf files are accepted for corpus upload.",
            status_code=400,
        )

    stem = Path(basename).stem
    safe_stem = _SAFE_STEM_RE.sub("_", stem).strip("._-")
    if not safe_stem:
        raise UploadValidationError("Filename does not contain valid characters.", status_code=400)
    if len(safe_stem) > 100:
        safe_stem = safe_stem[:100]
    return f"{safe_stem}.pdf"


def validate_pdf_payload(payload: bytes, max_size_bytes: int | None = None) -> bytes:
    """Verify non-empty PDF payload within byte ceiling and starting with %PDF- magic bytes."""
    cap = max_size_bytes if max_size_bytes is not None else settings.max_upload_size_mb * 1024 * 1024
    if not payload:
        raise UploadValidationError("Uploaded file is empty.", status_code=400)
    if len(payload) > cap:
        raise UploadValidationError(
            f"Uploaded file exceeds the maximum allowed size of {cap // (1024 * 1024) or 1} MB.",
            status_code=413,
        )
    if not payload.startswith(_PDF_MAGIC):
        raise UploadValidationError(
            "Invalid file signature: uploaded payload is not a valid PDF document.",
            status_code=400,
        )
    return payload


def save_validated_pdf_upload(
    raw_filename: str | None,
    payload: bytes,
    target_dir: Path | None = None,
    max_size_bytes: int | None = None,
) -> ValidatedUploadResult:
    """Sanitize filename, validate PDF payload, enforce containment inside target_dir, and save."""
    safe_name = sanitize_pdf_filename(raw_filename)
    valid_bytes = validate_pdf_payload(payload, max_size_bytes=max_size_bytes)

    root = (target_dir or settings.raw_data_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)

    candidate = (root / safe_name).resolve()
    if not candidate.is_relative_to(root):
        raise UploadValidationError("Resolved upload path escapes raw corpus directory.", status_code=400)

    if candidate.exists():
        stem = Path(safe_name).stem
        unique_name = f"{stem}_{uuid.uuid4().hex[:8]}.pdf"
        candidate = (root / unique_name).resolve()
        if not candidate.is_relative_to(root):
            raise UploadValidationError("Resolved upload path escapes raw corpus directory.", status_code=400)
        safe_name = unique_name

    candidate.write_bytes(valid_bytes)
    return ValidatedUploadResult(
        sanitized_filename=safe_name,
        saved_path=candidate,
        size_bytes=len(valid_bytes),
    )
