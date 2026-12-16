"""Tests for PDF and HTML legal document parsing."""

from __future__ import annotations

import sys
from pathlib import Path

import pymupdf

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.parser import LegalDocumentParser  # noqa: E402


def _build_sample_pdf(pdf_path: Path, pages_text: list[str]) -> None:
    doc = pymupdf.open()
    for text in pages_text:
        page = doc.new_page()
        page.insert_text((72, 72), text, fontsize=11)
    doc.save(pdf_path)
    doc.close()


def test_pdf_extraction_and_multipage_section(tmp_path: Path) -> None:
    """Verify PyMuPDF extracts section numbers, headings, and multi-page sections."""
    pdf_file = tmp_path / "sample_act.pdf"
    page1 = (
        "CHAPTER I\n"
        "1. Short title and commencement.\n"
        "(1) This Act may be called the Sample Information Act, 2025.\n"
        "2. Definitions.\n"
        "(a) 'computer' means an electronic device.\n"
        "43. Penalty for damage to computer system.\n"
        "If any person without permission of the owner—\n"
        "(a) accesses such computer system;\n"
    )
    page2 = (
        "(b) downloads or copies any data from such computer system,\n"
        "he shall be liable to pay damages by way of compensation.\n"
        "44. Penalty for failure to furnish return.\n"
        "If any person fails to furnish information, he shall be liable to a penalty.\n"
    )
    _build_sample_pdf(pdf_file, [page1, page2])

    parser = LegalDocumentParser()
    result = parser.parse_file(pdf_file, document_identifier="Sample Act", strategy="it_act")

    assert result.summary.total_pages == 2
    assert result.summary.successfully_parsed_sections == 4
    assert result.summary.failed_or_unrecognized_sections == []

    sec43 = next(s for s in result.sections if s.section_number == "43")
    assert sec43.heading == "Penalty for damage to computer system"
    assert sec43.page_number == 1
    assert sec43.end_page_number == 2
    assert sec43.source_location == "PDF pp. 1-2"
    assert "(a) accesses such computer system;" in sec43.full_text
    assert "(b) downloads or copies any data" in sec43.full_text
    assert "he shall be liable to pay damages" in sec43.full_text


def test_pdf_duplicate_section_detection(tmp_path: Path) -> None:
    """Verify duplicate section numbers are detected and reported in ParsingSummary."""
    pdf_file = tmp_path / "dup_act.pdf"
    page1 = (
        "1. Short title.\n"
        "(1) Sample Act.\n"
        "1. Short title.\n"
        "(1) Duplicate entry.\n"
    )
    _build_sample_pdf(pdf_file, [page1])

    parser = LegalDocumentParser()
    result = parser.parse_file(pdf_file, document_identifier="Dup Act", strategy="generic_pdf")

    assert result.summary.total_sections_detected == 2
    assert result.summary.successfully_parsed_sections == 1
    assert result.summary.duplicate_sections == ["1"]
    assert any("Duplicate section '1'" in w for w in result.summary.warnings)


def test_html_extraction_with_semantic_sections(tmp_path: Path) -> None:
    """Verify BeautifulSoup4 extraction preserves headings, clauses, and HTML locations."""
    html_file = tmp_path / "sample_rules.html"
    html_file.write_text(
        """
        <html>
          <head><title>Sample IT Rules</title><style>.x { color: red; }</style></head>
          <body>
            <nav>Navigation links to ignore</nav>
            <section id="sec-1" data-section="1">
              <h2>1. Short title and commencement</h2>
              <p>(1) These rules may be called the Sample Rules, 2025.</p>
            </section>
            <section id="sec-3A" data-section="3A">
              <h2>3A. Appeal to Grievance Appellate Committee</h2>
              <p>(1) Any person aggrieved may prefer an appeal.</p>
              <p>(a) Within thirty days of receipt of communication.</p>
            </section>
          </body>
        </html>
        """,
        encoding="utf-8",
    )

    parser = LegalDocumentParser()
    result = parser.parse_file(html_file, document_identifier="Sample Rules")

    assert result.summary.strategy_used == "html"
    assert result.summary.successfully_parsed_sections == 2
    rule_3a = next(s for s in result.sections if s.section_number == "3A")
    assert rule_3a.heading == "3A. Appeal to Grievance Appellate Committee"
    assert rule_3a.page_number is None
    assert rule_3a.source_location == "HTML #sec-3A"
    assert "(1) Any person aggrieved" in rule_3a.full_text
    assert "(a) Within thirty days" in rule_3a.full_text
    assert "Navigation links to ignore" not in rule_3a.full_text


def test_non_section_numbers_not_treated_as_new_sections(tmp_path: Path) -> None:
    """Verify wrapped years or out-of-range numbers inside text do not split active sections."""
    pdf_file = tmp_path / "rules_wrap.pdf"
    page1 = (
        "1. Short title.—(1) These rules apply from 2021.\n"
        "2. Definitions.—(1) Reference to Companies Act,\n"
        "2013.\n"
        "shall mean the Companies Act, 2013.\n"
    )
    _build_sample_pdf(pdf_file, [page1])

    parser = LegalDocumentParser()
    result = parser.parse_file(pdf_file, document_identifier="IT Rules", strategy="it_rules")

    assert [s.section_number for s in result.sections] == ["1", "2"]
    sec2 = result.sections[1]
    assert "Companies Act, 2013" in sec2.full_text or "2013." in sec2.full_text


def test_multiline_emdash_heading_and_sixth_seventh_schedules(tmp_path: Path) -> None:
    """Verify wrapped rule headings and Sixth/Seventh Schedules parse cleanly."""
    pdf_file = tmp_path / "dpdp_rules_sample.pdf"
    page1 = (
        "1. Short title and commencement.--(1) These rules apply to data.\n"
        "11. Verifiable consent for processing of personal data of person with\n"
        "disability who has lawful guardian.--(1) A Data Fiduciary shall obtain consent.\n"
        "SIXTH SCHEDULE\n"
        "1. Classes of officials.--Officers on deputation.\n"
        "SEVENTH SCHEDULE\n"
        "1. Purpose of calling for information.\n"
    )
    _build_sample_pdf(pdf_file, [page1])

    parser = LegalDocumentParser()
    result = parser.parse_file(pdf_file, document_identifier="DPDP Rules", strategy="dpdp_rules")

    nums = [s.section_number for s in result.sections]
    assert nums == ["1", "11", "Sixth Schedule", "Seventh Schedule"]
    sec11 = next(s for s in result.sections if s.section_number == "11")
    assert sec11.heading == "Verifiable consent for processing of personal data of person with disability who has lawful guardian"


def test_real_official_pdfs_audit_checks() -> None:
    """Verify real downloaded official PDFs in data/raw/ meet Day 1 audit assertions."""
    raw_dir = PROJECT_ROOT / "data" / "raw"
    parser = LegalDocumentParser()

    dpdp_act = raw_dir / "dpdp_act_2023.pdf"
    if dpdp_act.exists():
        res = parser.parse_file(dpdp_act, document_identifier="DPDP Act 2023")
        assert res.summary.successfully_parsed_sections == 45
        by_num = {s.section_number: s for s in res.sections}
        assert by_num["1"].heading == "Short title and commencement"
        assert by_num["6"].heading == "Consent"
        assert by_num["8"].heading == "General obligations of Data Fiduciary"
        assert by_num["44"].heading == "Amendments to certain Acts"

    dpdp_rules = raw_dir / "dpdp_rules_2025.pdf"
    if dpdp_rules.exists():
        res = parser.parse_file(dpdp_rules, document_identifier="DPDP Rules 2025")
        assert res.summary.successfully_parsed_sections == 30
        nums = {s.section_number for s in res.sections}
        assert {"Sixth Schedule", "Seventh Schedule"}.issubset(nums)

    it_rules = raw_dir / "it_rules_2021_updated_2026_02_26.pdf"
    if it_rules.exists():
        res = parser.parse_file(it_rules, document_identifier="IT Rules 2021")
        assert res.summary.successfully_parsed_sections == 25
        by_num = {s.section_number: s for s in res.sections}
        assert by_num["3"].heading == "Due diligence by an intermediary"
        assert by_num["3A"].heading == "Appeal to Grievance Appellate Committee(s)"
        assert by_num["7"].heading == "Non-observance of Rules"
        assert by_num["11"].heading == "Self-Regulating mechanism at Level I"
        assert by_num["12"].heading == "Self-regulating body"
        assert by_num["14"].heading == "Inter-Departmental Committee"
        assert "synthetically generated information" in by_num["2"].full_text.lower()
        assert "bharatiya nyaya sanhita, 2023 (45 of 2023) read with" in " ".join(by_num["3"].full_text.split()).lower()

    dpdp_corr = raw_dir / "dpdp_rules_corrigendum_2025_12_10.pdf"
    if dpdp_corr.exists():
        res = parser.parse_file(dpdp_corr, document_identifier="DPDP Rules Corrigendum", strategy="gazette_notice")
        assert res.summary.successfully_parsed_sections == 1
        assert res.sections[0].section_number == "G.S.R. 892(E)"
        assert "given in such order" in res.sections[0].full_text

    dpdp_rod = raw_dir / "dpdp_removal_of_difficulties_order_2026_10_05.pdf"
    if dpdp_rod.exists():
        res = parser.parse_file(dpdp_rod, document_identifier="DPDP Removal of Difficulties Order", strategy="gazette_notice")
        assert res.summary.successfully_parsed_sections == 1
        assert res.sections[0].section_number == "S.O. 5458(E)"
        assert "child or of a person with disability" in " ".join(res.sections[0].full_text.split())


def test_hyphenated_rule_headings_do_not_truncate() -> None:
    """Regression (BUG-07): Intra-word hyphens never act as heading delimiters."""
    from app.parser import _split_heading_and_body

    h1, b1 = _split_heading_and_body("Non-observance of Rules.—Where an intermediary fails to observe these rules.")
    assert h1 == "Non-observance of Rules"
    assert b1.startswith("Where an intermediary")

    h2, b2 = _split_heading_and_body("Self-regulating body.—(1) There may be one or more bodies.")
    assert h2 == "Self-regulating body"
    assert b2.startswith("(1) There may be")

    h3, b3 = _split_heading_and_body("Inter-Departmental Committee.—(1) The Ministry shall constitute.")
    assert h3 == "Inter-Departmental Committee"
    assert b3.startswith("(1) The Ministry")
