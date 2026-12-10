"""
tests/test_pdf_processor.py — Unit tests for PDF text extraction and chunking.
"""

from pathlib import Path
import pymupdf
import pytest

from modules.pdf_processor import extract_multiple_pdfs, extract_text_from_pdf
from modules.text_chunker import chunk_extracted_pages, split_text_into_chunks


def _create_pdf(path: Path, page_texts: list[str]) -> Path:
    """Helper to generate a multi-page PDF with specified text per page."""
    doc = pymupdf.open()
    for text in page_texts:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()
    return path


def test_extract_multipage_pdf_preserves_page_numbers(tmp_path: Path):
    pdf_path = _create_pdf(
        tmp_path / "study_a.pdf",
        [
            "Page one introduces Algorithm X.",
            "Page two reports 95% accuracy on MNIST.",
            "Page three concludes Algorithm X outperforms baselines.",
        ],
    )

    res = extract_text_from_pdf(pdf_path)
    assert res["success"] is True
    assert res["paper_name"] == "study_a.pdf"
    assert res["total_pages"] == 3
    assert res["empty_pages"] == []
    assert res["is_scanned"] is False
    assert [p["page_number"] for p in res["pages"]] == [1, 2, 3]
    assert "Algorithm X" in res["pages"][0]["text"]
    assert "95% accuracy" in res["pages"][1]["text"]


def test_extract_pdf_skips_empty_pages_and_warns(tmp_path: Path):
    pdf_path = _create_pdf(
        tmp_path / "with_blank.pdf",
        ["First page claim.", "", "Third page conclusion."],
    )

    res = extract_text_from_pdf(pdf_path)
    assert res["success"] is True
    assert res["total_pages"] == 3
    assert res["empty_pages"] == [2]
    assert [p["page_number"] for p in res["pages"]] == [1, 3]
    assert any("page 2" in w for w in res["warnings"])


def test_extract_scanned_pdf_reports_ocr_unsupported(tmp_path: Path):
    pdf_path = _create_pdf(tmp_path / "scanned.pdf", ["", ""])

    res = extract_text_from_pdf(pdf_path)
    assert res["success"] is False
    assert res["is_scanned"] is True
    assert res["pages"] == []
    assert "OCR is not supported" in res["error"]


def test_extract_password_protected_pdf(tmp_path: Path):
    pdf_path = tmp_path / "locked.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Secret research findings.")
    doc.save(
        str(pdf_path),
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw="secret123",
        owner_pw="owner123",
    )
    doc.close()

    res = extract_text_from_pdf(pdf_path)
    assert res["success"] is False
    assert "password-protected" in res["error"]


def test_extract_corrupted_empty_and_missing_pdfs(tmp_path: Path):
    corrupt_path = tmp_path / "corrupt.pdf"
    corrupt_path.write_bytes(b"%PDF-1.4\nnot valid pdf objects")
    res_corrupt = extract_text_from_pdf(corrupt_path)
    assert res_corrupt["success"] is False
    assert "Could not extract text" in res_corrupt["error"]

    empty_path = tmp_path / "empty.pdf"
    empty_path.write_bytes(b"")
    res_empty = extract_text_from_pdf(empty_path)
    assert res_empty["success"] is False
    assert "empty" in res_empty["error"].lower()

    res_missing = extract_text_from_pdf(tmp_path / "does_not_exist.pdf")
    assert res_missing["success"] is False
    assert "File not found" in res_missing["error"]


def test_extract_multiple_pdfs_aggregates_pages_and_errors(tmp_path: Path):
    p1 = _create_pdf(tmp_path / "p1.pdf", ["Paper 1 findings."])
    p2 = _create_pdf(tmp_path / "p2_scanned.pdf", [""])

    batch = extract_multiple_pdfs(
        [
            {"filename": "p1.pdf", "path": str(p1)},
            {"filename": "p2_scanned.pdf", "path": str(p2)},
        ]
    )

    assert len(batch["results"]) == 2
    assert len(batch["all_pages"]) == 1
    assert batch["all_pages"][0]["paper_name"] == "p1.pdf"
    assert batch["all_pages"][0]["page_number"] == 1
    assert len(batch["errors"]) == 1
    assert "OCR is not supported" in batch["errors"][0]


def test_text_chunker_preserves_metadata_and_overlap():
    long_text = " ".join(f"sentence_{i}_word" for i in range(120))
    pages = [
        {"paper_name": "paper_a.pdf", "page_number": 4, "text": long_text},
        {"paper_name": "paper_b.pdf", "page_number": 2, "text": "Short page text."},
    ]

    chunks = chunk_extracted_pages(pages, chunk_size=300, chunk_overlap=50)
    assert len(chunks) >= 3

    a_chunks = [c for c in chunks if c["paper_name"] == "paper_a.pdf"]
    b_chunks = [c for c in chunks if c["paper_name"] == "paper_b.pdf"]

    assert all(c["page_number"] == 4 for c in a_chunks)
    assert all(c["char_count"] <= 300 for c in a_chunks)
    # Verify overlap: suffix of chunk 1 shares words with prefix of chunk 2
    assert a_chunks[0]["text"][-25:] in a_chunks[1]["text"] or any(
        w in a_chunks[1]["text"] for w in a_chunks[0]["text"].split()[-5:]
    )

    assert len(b_chunks) == 1
    assert b_chunks[0]["page_number"] == 2
    assert b_chunks[0]["text"] == "Short page text."


def test_split_text_into_chunks_validates_params():
    with pytest.raises(ValueError):
        split_text_into_chunks("hello", chunk_size=0, chunk_overlap=0)
    with pytest.raises(ValueError):
        split_text_into_chunks("hello", chunk_size=100, chunk_overlap=100)
