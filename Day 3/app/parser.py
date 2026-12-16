"""Reusable PDF and HTML legal document parser for Indian Acts and Rules."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import pymupdf
from bs4 import BeautifulSoup


StrategyName = Literal[
    "auto",
    "it_act",
    "dpdp_act",
    "it_rules",
    "dpdp_rules",
    "gazette_notice",
    "jan_vishwas_it_act",
    "generic_pdf",
    "html",
]

_SCHEDULE_HEADING_RE = re.compile(
    r"^(?:THE\s+)?(?:(FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH|NINTH|TENTH)\s+)?SCHEDULE(?:\s+[IVX]+)?$|^APPENDIX$",
    re.IGNORECASE,
)

_CHAPTER_OR_PART_RE = re.compile(
    r"^(?:CHAPTER\s+[IVXLCDM]+|PART\s+[IVXLCDM]+)\b",
    re.IGNORECASE,
)

# Matches statutory section/rule header at line start, optionally preceded by amendment footnote marker like "1[3A."
_SECTION_LINE_RE = re.compile(
    r"^(?:(?P<footnote>\d+)\[)?(?P<sec>\d{1,3}[A-Z]{0,2})\.\s*(?P<rest>.*)$"
)

# Gazette headers/footers that should be stripped without altering legal text
_GAZETTE_NOISE_RES = [
    re.compile(r"^THE\s+GAZETTE\s+OF\s+INDIA\s*:?\s*EXTRAORDINARY\s*$", re.IGNORECASE),
    re.compile(r"^\[?PART\s+II\s*[—–-]+\s*(?:SEC(?:TION)?\.?\s*\d+(?:\([a-z]+\))?)?\]?\s*$", re.IGNORECASE),
    re.compile(r"^SEC\.\s*1\]\s*$", re.IGNORECASE),
    re.compile(r"^\[भाग\s+II.*$", re.IGNORECASE),
    re.compile(r"^भारत\s+का\s+रा[जजि]पत्र.*$", re.IGNORECASE),
    re.compile(r"^\d{1,3}\s*$"),
]

_SUBSECTION_OR_CLAUSE_RE = re.compile(
    r"^(?:\(\d+[A-Za-z]?\)|\([a-z]{1,2}\)|\([ivxlcdm]+\))\s+"
)


@dataclass
class ParsedSection:
    """Normalized representation of a parsed legal section, rule, or schedule."""

    section_number: str
    heading: str
    full_text: str
    document_identifier: str
    subsections: list[str] = field(default_factory=list)
    page_number: int | None = None
    end_page_number: int | None = None
    source_location: str = ""
    chapter_or_part: str | None = None


@dataclass
class ParsingSummary:
    """Structured diagnostic summary produced for each parsed document."""

    document_identifier: str
    strategy_used: str
    total_pages: int
    total_sections_detected: int
    successfully_parsed_sections: int
    failed_or_unrecognized_sections: list[str] = field(default_factory=list)
    duplicate_sections: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class ParseResult:
    """Combined output of parsing a legal document."""

    sections: list[ParsedSection]
    summary: ParsingSummary


def normalize_legal_text(text: str) -> str:
    """Normalize line endings and excessive whitespace without altering legal meaning."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
    lines: list[str] = []
    for raw_line in text.splitlines():
        collapsed = re.sub(r"[ \t]+", " ", raw_line).strip()
        if collapsed:
            lines.append(collapsed)
        elif lines and lines[-1] != "":
            lines.append("")
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines).strip()


def extract_subsection_markers(text: str) -> list[str]:
    """Identify subsection/clause markers present within a section's body."""
    markers: list[str] = []
    seen: set[str] = set()
    for line in text.splitlines():
        match = _SUBSECTION_OR_CLAUSE_RE.match(line.strip())
        if match:
            token = match.group(0).strip()
            if token not in seen:
                seen.add(token)
                markers.append(token)
    return markers


def _is_gazette_noise(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    return any(pattern.match(stripped) for pattern in _GAZETTE_NOISE_RES)


def _split_heading_and_body(rest: str) -> tuple[str, str]:
    """Split a section/rule title from inline body text where delimited by em-dash or colon."""
    rest = rest.strip()
    if not rest:
        return "", ""

    # Pattern 1: "Short title and commencement. — (1)..." or "Non-observance of Rules.—Where..."
    # Require em/en-dash, dot+dash, or spaced hyphen so intra-word hyphens ("Non-observance", "Self-regulating") never split.
    dash_match = re.match(r"^([^\n]{2,260}?)(?:\.?\s*[—–]+|\.\s*-+|\s+-{1,3}\s+|--{1,2})\s*(.+)$", rest)
    if dash_match:
        heading = re.sub(r"^\(\d+\)\s*", "", dash_match.group(1).strip()).rstrip(".—–- ")
        return heading, dash_match.group(2).strip()

    # Pattern 2: "(1) Due diligence by an intermediary: An intermediary..."
    sub_colon = re.match(r"^(\(\d+\)\s+[^:\n]{3,120}):\s+(.+)$", rest)
    if sub_colon:
        heading = re.sub(r"^\(\d+\)\s*", "", sub_colon.group(1).strip())
        return heading, rest

    # Pattern 3: Standalone or wrapped heading line (e.g., "Penalty for damage to computer, computer system, etc.")
    if not rest.startswith("(") and len(rest) <= 220:
        return rest.rstrip(".—–- "), ""

    return "", rest


def _extract_dpdp_act_page_lines(page: pymupdf.Page) -> tuple[list[str], list[tuple[float, str]]]:
    """Extract main-column lines with y-positions and left-margin headings from DPDP Act Gazette PDF."""
    blocks = page.get_text("blocks")
    body_lines: list[tuple[float, str]] = []
    margin_notes: list[tuple[float, str]] = []

    for x0, y0, _x1, _y1, block_text, _block_no, block_type in blocks:
        if block_type != 0:
            continue
        cleaned = re.sub(r"\s+", " ", block_text).strip()
        if not cleaned or _is_gazette_noise(cleaned):
            continue
        # Left margin headings sit around x0=57 while body starts around x0=117+
        if x0 < 108.0:
            margin_notes.append((y0, cleaned))
        else:
            for line in block_text.splitlines():
                line_clean = re.sub(r"[ \t]+", " ", line).strip()
                if line_clean and not _is_gazette_noise(line_clean):
                    body_lines.append((y0, line_clean))

    body_lines.sort(key=lambda item: item[0])
    margin_notes.sort(key=lambda item: item[0])
    return [text for _, text in body_lines], margin_notes


def _match_margin_heading(
    sec_y: float,
    margin_notes: list[tuple[float, str]],
    used_indices: set[int],
) -> str:
    """Find the closest unused left-margin heading aligned vertically with a section start."""
    best_idx: int | None = None
    best_dist = 28.0
    for idx, (note_y, note_text) in enumerate(margin_notes):
        if idx in used_indices:
            continue
        if _is_gazette_noise(note_text) or re.match(r"^\d+\s+of\s+\d{4}\.?$", note_text):
            continue
        dist = abs(note_y - sec_y)
        if dist < best_dist:
            best_dist = dist
            best_idx = idx
    if best_idx is not None:
        used_indices.add(best_idx)
        cleaned_note = re.sub(r"\s+\d+\s+of\s+\d{4}\.?$", "", margin_notes[best_idx][1]).strip()
        return cleaned_note.rstrip(".")
    return ""


class LegalDocumentParser:
    """Reusable parser supporting Indian Acts and Rules in PDF and HTML formats."""

    def detect_strategy(self, file_path: Path, sample_text: str = "") -> StrategyName:
        """Select a document-appropriate parsing strategy from file extension and content."""
        suffix = file_path.suffix.lower()
        if suffix in {".html", ".htm"}:
            return "html"

        lower_name = file_path.name.lower()
        lower_text = sample_text.lower()
        if "digital personal data protection rules" in lower_text or "dpdp_rules" in lower_name:
            return "dpdp_rules"
        if "intermediary guidelines" in lower_text or "it_rules" in lower_name:
            return "it_rules"
        if "digital personal data protection act" in lower_text or "dpdp_act" in lower_name:
            return "dpdp_act"
        if "information technology act" in lower_text or "it_act" in lower_name or "itbill2000" in lower_name:
            return "it_act"
        return "generic_pdf"

    def parse_file(
        self,
        file_path: Path,
        document_identifier: str,
        strategy: StrategyName = "auto",
    ) -> ParseResult:
        """Parse a PDF or HTML legal document into normalized sections and a summary."""
        if not file_path.exists():
            raise FileNotFoundError(f"Legal document file not found: {file_path}")

        suffix = file_path.suffix.lower()
        if suffix in {".html", ".htm"} or strategy == "html":
            return self.parse_html(file_path, document_identifier=document_identifier)
        if suffix == ".pdf":
            return self.parse_pdf(file_path, document_identifier=document_identifier, strategy=strategy)
        raise ValueError(f"Unsupported legal document format '{suffix}' for {file_path}")

    def parse_pdf(
        self,
        file_path: Path,
        document_identifier: str,
        strategy: StrategyName = "auto",
    ) -> ParseResult:
        """Extract and structure sections from a legal PDF using PyMuPDF."""
        doc = pymupdf.open(file_path)
        try:
            total_pages = len(doc)
            if total_pages == 0:
                return ParseResult(
                    sections=[],
                    summary=ParsingSummary(
                        document_identifier=document_identifier,
                        strategy_used="empty_pdf",
                        total_pages=0,
                        total_sections_detected=0,
                        successfully_parsed_sections=0,
                        warnings=["PDF document contains 0 pages."],
                    ),
                )

            sample_pages = [doc[i].get_text("text") for i in range(min(total_pages, 5))]
            # For bilingual Gazette PDFs where first pages are Hindi, also sample middle pages
            if total_pages >= 25:
                sample_pages.append(doc[23].get_text("text"))
            sample_text = "\n".join(sample_pages)

            chosen = self.detect_strategy(file_path, sample_text) if strategy == "auto" else strategy

            if chosen == "dpdp_act":
                return self._parse_dpdp_act_pdf(doc, document_identifier, chosen)
            if chosen == "dpdp_rules":
                return self._parse_dpdp_rules_pdf(doc, document_identifier, chosen)
            if chosen == "gazette_notice":
                return self._parse_gazette_notice_pdf(doc, document_identifier, chosen)
            if chosen == "jan_vishwas_it_act":
                return self._parse_jan_vishwas_it_act_pdf(doc, document_identifier, chosen)
            return self._parse_standard_pdf(doc, document_identifier, chosen)
        finally:
            doc.close()

    def _parse_dpdp_act_pdf(
        self,
        doc: pymupdf.Document,
        document_identifier: str,
        strategy_used: str,
    ) -> ParseResult:
        """Parse DPDP Act 2023 Gazette PDF with coordinate-matched marginal headings."""
        total_pages = len(doc)
        raw_sections: list[ParsedSection] = []
        warnings: list[str] = []
        current: ParsedSection | None = None
        current_lines: list[str] = []
        current_chapter: str | None = None
        in_schedule = False

        def flush_current() -> None:
            nonlocal current, current_lines
            if current is None:
                return
            body = normalize_legal_text("\n".join(current_lines))
            current.full_text = body
            current.subsections = extract_subsection_markers(body)
            if current.end_page_number and current.page_number and current.end_page_number > current.page_number:
                current.source_location = f"PDF pp. {current.page_number}-{current.end_page_number}"
            elif current.page_number:
                current.source_location = f"PDF p. {current.page_number}"
            raw_sections.append(current)
            current = None
            current_lines = []

        for page_idx in range(total_pages):
            page_num = page_idx + 1
            page = doc[page_idx]
            blocks = sorted(page.get_text("blocks"), key=lambda b: (round(b[1], 1), b[0]))
            margin_notes: list[tuple[float, str]] = []
            body_blocks: list[tuple[float, str]] = []

            for x0, y0, _x1, _y1, text, _bno, btype in blocks:
                if btype != 0:
                    continue
                cleaned = re.sub(r"\s+", " ", text).strip()
                if not cleaned or _is_gazette_noise(cleaned):
                    continue
                if x0 < 108.0 or x0 > 475.0:
                    margin_notes.append((y0, cleaned))
                else:
                    body_blocks.append((y0, text))

            used_margins: set[int] = set()
            for y0, block_text in body_blocks:
                for raw_line in block_text.splitlines():
                    line = re.sub(r"[ \t]+", " ", raw_line).strip()
                    if not line or _is_gazette_noise(line):
                        continue

                    if _SCHEDULE_HEADING_RE.match(line):
                        flush_current()
                        in_schedule = True
                        current = ParsedSection(
                            section_number=line.title(),
                            heading=line.title(),
                            full_text="",
                            document_identifier=document_identifier,
                            page_number=page_num,
                            end_page_number=page_num,
                            chapter_or_part=current_chapter,
                        )
                        current_lines = [line]
                        continue

                    if in_schedule:
                        if current is not None:
                            current.end_page_number = page_num
                            current_lines.append(line)
                        continue

                    if _CHAPTER_OR_PART_RE.match(line) and len(line) < 80:
                        current_chapter = line
                        continue

                    sec_match = _SECTION_LINE_RE.match(line)
                    if sec_match and self._looks_like_act_section(sec_match.group("sec"), sec_match.group("rest"), current):
                        sec_num = sec_match.group("sec")
                        rest = sec_match.group("rest").strip()
                        heading = _match_margin_heading(y0, margin_notes, used_margins)
                        flush_current()
                        current = ParsedSection(
                            section_number=sec_num,
                            heading=heading or f"Section {sec_num}",
                            full_text="",
                            document_identifier=document_identifier,
                            page_number=page_num,
                            end_page_number=page_num,
                            chapter_or_part=current_chapter,
                        )
                        if rest:
                            current_lines.append(f"{sec_num}. {rest}")
                        else:
                            current_lines.append(line)
                        continue

                    if current is not None:
                        current.end_page_number = page_num
                        current_lines.append(line)

        flush_current()
        return self._finalize_parse_result(raw_sections, document_identifier, strategy_used, total_pages, warnings)

    def _parse_dpdp_rules_pdf(
        self,
        doc: pymupdf.Document,
        document_identifier: str,
        strategy_used: str,
    ) -> ParseResult:
        """Parse bilingual DPDP Rules 2025 Gazette PDF starting at the English notification."""
        start_idx = 0
        for idx in range(len(doc)):
            txt = doc[idx].get_text("text")
            if "MINISTRY OF ELECTRONICS AND INFORMATION TECHNOLOGY" in txt and "G.S.R." in txt:
                start_idx = idx
                break

        warnings: list[str] = []
        if start_idx > 0:
            warnings.append(
                f"Skipped pages 1-{start_idx} (Hindi Gazette text); parsed English notification from page {start_idx + 1}."
            )

        return self._parse_standard_pdf(
            doc,
            document_identifier=document_identifier,
            strategy_used=strategy_used,
            start_page_index=start_idx,
            initial_warnings=warnings,
        )

    def _parse_gazette_notice_pdf(
        self,
        doc: pymupdf.Document,
        document_identifier: str,
        strategy_used: str,
    ) -> ParseResult:
        """Parse bilingual/English official Gazette notification or corrigendum PDF."""
        total_pages = len(doc)
        english_pages: list[tuple[int, str]] = []
        warnings: list[str] = []

        for idx in range(total_pages):
            txt = doc[idx].get_text("text").strip()
            if not txt:
                continue
            if "MINISTRY OF ELECTRONICS" in txt or "MINISTRY OF INFORMATION TECHNOLOGY" in txt or "NOTIFICATION" in txt or "CORRIGENDA" in txt or "ORDER" in txt:
                # Prefer English portion when Hindi and English share a page
                for marker in (
                    "MINISTRY OF ELECTRONICS AND INFORMATION TECHNOLOGY",
                    "MINISTRY OF INFORMATION TECHNOLOGY",
                ):
                    if marker in txt:
                        prefix = txt[:txt.find(marker)]
                        if any(0x0900 <= ord(c) <= 0x097F for c in prefix):
                            txt = txt[txt.find(marker):]
                        break
                english_pages.append((idx + 1, txt))
            elif english_pages:
                english_pages.append((idx + 1, txt))

        if not english_pages:
            raw_text = normalize_legal_text("\n".join(doc[i].get_text("text") for i in range(total_pages)))
            if not raw_text:
                warnings.append("Image-only scanned PDF without embedded text layer; OCR is excluded.")
                return ParseResult(
                    sections=[],
                    summary=ParsingSummary(
                        document_identifier=document_identifier,
                        strategy_used=strategy_used,
                        total_pages=total_pages,
                        total_sections_detected=0,
                        successfully_parsed_sections=0,
                        warnings=warnings,
                    ),
                )
            english_pages = [(1, raw_text)]

        combined = normalize_legal_text("\n".join(text for _p, text in english_pages))
        start_p = english_pages[0][0]
        end_p = english_pages[-1][0]
        loc = f"PDF pp. {start_p}-{end_p}" if end_p > start_p else f"PDF p. {start_p}"

        heading_match = re.search(r"\b(?:G\.S\.R\.|S\.O\.)\s*\d+\(E\)", combined)
        sec_num = heading_match.group(0) if heading_match else "Notice"
        section = ParsedSection(
            section_number=sec_num,
            heading=document_identifier,
            full_text=combined,
            document_identifier=document_identifier,
            subsections=extract_subsection_markers(combined),
            page_number=start_p,
            end_page_number=end_p,
            source_location=loc,
        )
        return self._finalize_parse_result([section], document_identifier, strategy_used, total_pages, warnings)

    def _parse_jan_vishwas_it_act_pdf(
        self,
        doc: pymupdf.Document,
        document_identifier: str,
        strategy_used: str,
    ) -> ParseResult:
        """Extract Serial No. 32 (Information Technology Act, 2000 amendments) from Jan Vishwas Act, 2023."""
        total_pages = len(doc)
        matched_pages: list[tuple[int, str]] = []
        for idx in range(total_pages):
            txt = doc[idx].get_text("text")
            if idx in (59, 60, 61) or ("The Information" in txt and "Technology" in txt and "Act, 2000" in txt and idx > 5):
                matched_pages.append((idx + 1, txt))

        if not matched_pages:
            return self._parse_standard_pdf(doc, document_identifier, strategy_used)

        combined = normalize_legal_text("\n".join(text for _p, text in matched_pages))
        start_p = matched_pages[0][0]
        end_p = matched_pages[-1][0]
        section = ParsedSection(
            section_number="Serial 32",
            heading="Amendments to the Information Technology Act, 2000 (21 of 2000)",
            full_text=combined,
            document_identifier=document_identifier,
            subsections=extract_subsection_markers(combined),
            page_number=start_p,
            end_page_number=end_p,
            source_location=f"PDF pp. {start_p}-{end_p}",
        )
        warnings = [
            f"Extracted Serial No. 32 (IT Act, 2000 amendments) from {total_pages}-page Jan Vishwas Act, 2023 Gazette PDF."
        ]
        return self._finalize_parse_result([section], document_identifier, strategy_used, total_pages, warnings)

    def _parse_standard_pdf(
        self,
        doc: pymupdf.Document,
        document_identifier: str,
        strategy_used: str,
        start_page_index: int = 0,
        initial_warnings: list[str] | None = None,
    ) -> ParseResult:
        """Parse standard Indian Act or Rules PDFs (IT Act 2000, IT Rules 2021, DPDP Rules 2025)."""
        total_pages = len(doc)
        raw_sections: list[ParsedSection] = []
        warnings: list[str] = list(initial_warnings or [])
        current: ParsedSection | None = None
        current_lines: list[str] = []
        current_chapter: str | None = None
        in_schedule = False
        pending_heading_section: bool = False
        blank_pages = 0

        def flush_current() -> None:
            nonlocal current, current_lines, pending_heading_section
            if current is None:
                return
            body = normalize_legal_text("\n".join(current_lines))
            current.full_text = body
            current.subsections = extract_subsection_markers(body)
            if current.end_page_number and current.page_number and current.end_page_number > current.page_number:
                current.source_location = f"PDF pp. {current.page_number}-{current.end_page_number}"
            elif current.page_number:
                current.source_location = f"PDF p. {current.page_number}"
            raw_sections.append(current)
            current = None
            current_lines = []
            pending_heading_section = False

        for page_idx in range(start_page_index, total_pages):
            page_num = page_idx + 1
            text = doc[page_idx].get_text("text")
            if not text.strip():
                blank_pages += 1
                continue

            for raw_line in text.splitlines():
                line = re.sub(r"[ \t]+", " ", raw_line).strip()
                if not line or _is_gazette_noise(line):
                    continue

                # Schedule / Appendix boundary prevents schedule numbered items (1., 2., ...) from colliding with sections
                if _SCHEDULE_HEADING_RE.match(line):
                    flush_current()
                    in_schedule = True
                    schedule_name = "Appendix" if line.upper() == "APPENDIX" else line.title()
                    current = ParsedSection(
                        section_number=schedule_name,
                        heading=schedule_name,
                        full_text="",
                        document_identifier=document_identifier,
                        page_number=page_num,
                        end_page_number=page_num,
                        chapter_or_part=current_chapter,
                    )
                    current_lines = [line]
                    continue

                if in_schedule:
                    if current is not None:
                        current.end_page_number = page_num
                        current_lines.append(line)
                    continue

                if _CHAPTER_OR_PART_RE.match(line) and len(line) < 90:
                    current_chapter = line
                    continue

                sec_match = _SECTION_LINE_RE.match(line)
                if sec_match and self._looks_like_standard_section(
                    sec_match.group("sec"),
                    sec_match.group("rest"),
                    strategy_used,
                    current,
                ):
                    sec_num = sec_match.group("sec")
                    rest = sec_match.group("rest").strip()
                    heading, inline_body = _split_heading_and_body(rest)

                    flush_current()
                    current = ParsedSection(
                        section_number=sec_num,
                        heading=heading,
                        full_text="",
                        document_identifier=document_identifier,
                        page_number=page_num,
                        end_page_number=page_num,
                        chapter_or_part=current_chapter,
                    )
                    # Track wrapped multi-line heading when the heading had no terminal period/dash yet
                    has_dash_split = bool(inline_body) or bool(re.search(r"[—–]\s*$", rest))
                    pending_heading_section = bool(heading and not has_dash_split and not rest.endswith(".") and "(" not in rest)
                    if inline_body:
                        current_lines.append(f"{sec_num}. {rest}")
                    else:
                        current_lines.append(line)
                    continue

                if current is not None:
                    current.end_page_number = page_num
                    # Complete wrapped heading across lines (IT Act or Rules wrapped em-dash headings)
                    if pending_heading_section and not line.startswith("("):
                        dash_cont = re.match(r"^(.*?)\s*[—–-]{1,3}\s*(.*)$", line)
                        if dash_cont:
                            tail_heading = dash_cont.group(1).strip().rstrip(". ")
                            if tail_heading:
                                current.heading = f"{current.heading} {tail_heading}".strip()
                            pending_heading_section = False
                        elif len(line) < 120:
                            current.heading = f"{current.heading} {line.rstrip('.—–- ')}".strip()
                            pending_heading_section = not line.endswith(".")
                        else:
                            pending_heading_section = False
                    else:
                        pending_heading_section = False
                    current_lines.append(line)

        flush_current()
        if blank_pages > 0:
            warnings.append(f"{blank_pages} page(s) contained no extractable text layer (cover or scanned page).")
        return self._finalize_parse_result(raw_sections, document_identifier, strategy_used, total_pages, warnings)

    @staticmethod
    def _looks_like_act_section(sec_num: str, rest: str, current: ParsedSection | None) -> bool:
        num_part = int(re.match(r"^\d+", sec_num).group(0))
        if num_part == 0 or num_part > 300:
            return False
        if current is None and num_part != 1:
            return False
        if current is not None:
            prev_match = re.match(r"^(\d+)", current.section_number)
            if prev_match:
                prev_num = int(prev_match.group(1))
                # Prevent out-of-order inline citations (e.g. "2013." or "2.") from splitting active sections
                if num_part < prev_num or num_part > prev_num + 15:
                    return False
        return bool(rest) and (rest.startswith("(") or rest[0].isupper())

    @staticmethod
    def _looks_like_standard_section(
        sec_num: str,
        rest: str,
        strategy_used: str,
        current: ParsedSection | None,
    ) -> bool:
        num_part = int(re.match(r"^\d+", sec_num).group(0))
        if num_part == 0 or num_part > 300:
            return False
        if not rest:
            return False
        # Before section 1 starts, ignore preamble numbered citations
        if current is None and num_part != 1:
            return False
        if current is not None:
            prev_match = re.match(r"^(\d+)", current.section_number)
            if prev_match:
                prev_num = int(prev_match.group(1))
                # Avoid splitting on wrapped clause numbers like "1. ..." when we are already at Section 40
                if num_part < prev_num and not (num_part == prev_num and sec_num != current.section_number):
                    return False
        # Must start with uppercase letter or subsection marker "(1)"
        if not (rest[0].isupper() or rest.startswith("(")):
            return False
        # In IT Rules, "(1)" inside a sub-clause without title shouldn't trigger unless followed by heading/colon
        if strategy_used == "it_rules" and rest.startswith("(") and ":" not in rest and "—" not in rest:
            return False
        return True

    def parse_html(self, file_path: Path, document_identifier: str) -> ParseResult:
        """Extract sections from structured HTML legal documents using BeautifulSoup4."""
        html_content = file_path.read_text(encoding="utf-8", errors="replace")
        soup = BeautifulSoup(html_content, "html.parser")

        for tag in soup(["script", "style", "nav", "header", "footer"]):
            tag.decompose()

        raw_sections: list[ParsedSection] = []
        warnings: list[str] = []

        # Strategy A: Explicit semantic section containers (e.g. <section data-section="43"> or .legal-section)
        semantic_nodes = soup.select("section[data-section], div[data-section], article[data-section], .legal-section")
        if semantic_nodes:
            for idx, node in enumerate(semantic_nodes, start=1):
                sec_num = (node.get("data-section") or "").strip()
                heading_el = node.find(["h1", "h2", "h3", "h4", "strong"])
                heading = heading_el.get_text(" ", strip=True) if heading_el else ""
                if not sec_num and heading:
                    m = _SECTION_LINE_RE.match(heading)
                    if m:
                        sec_num = m.group("sec")
                        heading = m.group("rest").strip().rstrip(".")
                if not sec_num:
                    warnings.append(f"Skipped HTML section container #{idx} without a section number.")
                    continue
                body = normalize_legal_text(node.get_text("\n", strip=True))
                anchor = node.get("id") or f"section-{sec_num}"
                raw_sections.append(
                    ParsedSection(
                        section_number=sec_num,
                        heading=heading.rstrip("."),
                        full_text=body,
                        document_identifier=document_identifier,
                        subsections=extract_subsection_markers(body),
                        page_number=None,
                        source_location=f"HTML #{anchor}",
                    )
                )
            return self._finalize_parse_result(raw_sections, document_identifier, "html", 1, warnings)

        # Strategy B: Headings + sibling paragraphs/lists
        text_lines = [
            re.sub(r"[ \t]+", " ", line).strip()
            for line in soup.get_text("\n").splitlines()
            if line.strip()
        ]
        current: ParsedSection | None = None
        current_lines: list[str] = []

        def flush_html() -> None:
            nonlocal current, current_lines
            if current is None:
                return
            body = normalize_legal_text("\n".join(current_lines))
            current.full_text = body
            current.subsections = extract_subsection_markers(body)
            raw_sections.append(current)
            current = None
            current_lines = []

        for line in text_lines:
            match = _SECTION_LINE_RE.match(line)
            if match and self._looks_like_standard_section(match.group("sec"), match.group("rest"), "html", current):
                sec_num = match.group("sec")
                rest = match.group("rest").strip()
                heading, _ = _split_heading_and_body(rest)
                flush_html()
                current = ParsedSection(
                    section_number=sec_num,
                    heading=heading or f"Section {sec_num}",
                    full_text="",
                    document_identifier=document_identifier,
                    page_number=None,
                    source_location=f"HTML section-{sec_num}",
                )
                current_lines = [line]
            elif current is not None:
                current_lines.append(line)

        flush_html()
        return self._finalize_parse_result(raw_sections, document_identifier, "html", 1, warnings)

    @staticmethod
    def _finalize_parse_result(
        raw_sections: list[ParsedSection],
        document_identifier: str,
        strategy_used: str,
        total_pages: int,
        warnings: list[str],
    ) -> ParseResult:
        """Detect duplicates, validate parsed sections, and construct the ParsingSummary."""
        seen: dict[str, ParsedSection] = {}
        final_sections: list[ParsedSection] = []
        duplicate_sections: list[str] = []
        failed_sections: list[str] = []

        for sec in raw_sections:
            sec_num = sec.section_number.strip()
            if not sec_num or not sec.full_text.strip():
                failed_sections.append(sec_num or "<empty>")
                warnings.append(f"Malformed or empty section encountered: '{sec_num}'.")
                continue

            if sec_num in seen:
                duplicate_sections.append(sec_num)
                warnings.append(
                    f"Duplicate section '{sec_num}' detected at {sec.source_location}; keeping first occurrence."
                )
                continue

            seen[sec_num] = sec
            final_sections.append(sec)

        if not final_sections:
            warnings.append("No legal sections could be extracted from the document.")

        summary = ParsingSummary(
            document_identifier=document_identifier,
            strategy_used=strategy_used,
            total_pages=total_pages,
            total_sections_detected=len(raw_sections),
            successfully_parsed_sections=len(final_sections),
            failed_or_unrecognized_sections=failed_sections,
            duplicate_sections=duplicate_sections,
            warnings=warnings,
        )
        return ParseResult(sections=final_sections, summary=summary)
