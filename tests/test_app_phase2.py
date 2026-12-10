"""
tests/test_app_phase2.py — Unit and Streamlit AppTest tests for Phase 2 UI & uploads.
"""

from pathlib import Path
from unittest.mock import patch

import pymupdf
from streamlit.testing.v1 import AppTest

import app


def _make_pdf_bytes(page_texts: list[str]) -> bytes:
    """Create valid in-memory PDF bytes with PyMuPDF for testing."""
    doc = pymupdf.open()
    for text in page_texts:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


SAMPLE_PDF_BYTES = _make_pdf_bytes(["Algorithm X achieves 95% accuracy on Dataset A."])
SECOND_PDF_BYTES = _make_pdf_bytes(["Paper 2: Algorithm Y achieves 88% accuracy on Dataset A."])
SCANNED_PDF_BYTES = _make_pdf_bytes(["", ""])


def test_validate_pdf_upload_accepts_valid_pdf():
    ok, msg = app.validate_pdf_upload("paper1.pdf", SAMPLE_PDF_BYTES, [])
    assert ok is True
    assert "successfully" in msg


def test_validate_pdf_upload_rejects_non_pdf_extension():
    ok, msg = app.validate_pdf_upload("notes.txt", SAMPLE_PDF_BYTES, [])
    assert ok is False
    assert "not a PDF file" in msg


def test_validate_pdf_upload_rejects_empty_file():
    ok, msg = app.validate_pdf_upload("empty.pdf", b"", [])
    assert ok is False
    assert "empty" in msg


def test_validate_pdf_upload_rejects_oversized_file():
    ok, msg = app.validate_pdf_upload(
        "huge.pdf",
        SAMPLE_PDF_BYTES,
        [],
        max_file_size_mb=0,
    )
    assert ok is False
    assert "exceeding" in msg


def test_validate_pdf_upload_rejects_missing_pdf_header():
    ok, msg = app.validate_pdf_upload("fake.pdf", b"Not actually a PDF", [])
    assert ok is False
    assert "missing PDF header" in msg


def test_validate_pdf_upload_rejects_duplicate_filename_and_hash():
    existing = [
        {
            "filename": "paper1.pdf",
            "file_hash": app.compute_file_hash(SAMPLE_PDF_BYTES),
        }
    ]
    ok_name, msg_name = app.validate_pdf_upload("PAPER1.PDF", SECOND_PDF_BYTES, existing)
    assert ok_name is False
    assert "Duplicate filename" in msg_name

    ok_hash, msg_hash = app.validate_pdf_upload("copy.pdf", SAMPLE_PDF_BYTES, existing)
    assert ok_hash is False
    assert "Duplicate content" in msg_hash


def test_validate_pdf_upload_enforces_max_papers():
    existing = [
        {"filename": f"paper{i}.pdf", "file_hash": f"hash{i}"}
        for i in range(5)
    ]
    ok, msg = app.validate_pdf_upload("paper6.pdf", SAMPLE_PDF_BYTES, existing, max_papers=5)
    assert ok is False
    assert "Maximum limit" in msg


def test_save_and_remove_pdf(tmp_path: Path):
    saved = app.save_uploaded_pdf("../unsafe_dir/paper1.pdf", SAMPLE_PDF_BYTES, upload_dir=tmp_path)
    assert saved.exists()
    assert saved.name == "paper1.pdf"
    assert saved.read_bytes() == SAMPLE_PDF_BYTES

    app.remove_saved_pdf({"path": str(saved)})
    assert not saved.exists()


APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def test_app_navigation_across_all_sections():
    at = AppTest.from_file(APP_PATH, default_timeout=10)
    at.run()
    assert not at.exception
    assert at.header[0].value == "Home / Dashboard"

    for section in app.NAV_SECTIONS:
        at.sidebar.radio(key="nav_section").set_value(section).run()
        assert not at.exception
        assert at.header[0].value == section


def test_app_upload_and_remove_flow(tmp_path: Path):
    class FakeUploadedFile:
        def __init__(self, name: str, data: bytes):
            self.name = name
            self._data = data

        def getvalue(self) -> bytes:
            return self._data

    with patch("config.UPLOAD_DIR", tmp_path):
        at = AppTest.from_file(APP_PATH, default_timeout=10)
        at.run()
        at.sidebar.radio(key="nav_section").set_value("Upload Research Papers").run()

        with patch(
            "streamlit.file_uploader",
            side_effect=[[FakeUploadedFile("paper1.pdf", SAMPLE_PDF_BYTES)], []],
        ):
            at.run()

        assert not at.exception
        assert len(at.session_state["uploaded_papers"]) == 1
        assert (tmp_path / "paper1.pdf").exists()

        # Click Remove button (file_uploader returns [] when uploader_key increments)
        remove_buttons = [b for b in at.button if b.label == "Remove"]
        assert len(remove_buttons) == 1
        with patch("streamlit.file_uploader", return_value=[]):
            remove_buttons[0].click().run()

        assert not at.exception
        assert len(at.session_state["uploaded_papers"]) == 0
        assert not (tmp_path / "paper1.pdf").exists()


def test_clear_all_resets_uploader_key_after_duplicate(tmp_path: Path):
    class FakeUploadedFile:
        def __init__(self, name: str, data: bytes):
            self.name = name
            self._data = data

        def getvalue(self) -> bytes:
            return self._data

    with patch("config.UPLOAD_DIR", tmp_path):
        at = AppTest.from_file(APP_PATH, default_timeout=10)
        at.run()
        at.sidebar.radio(key="nav_section").set_value("Upload Research Papers").run()

        with patch(
            "streamlit.file_uploader",
            side_effect=[[FakeUploadedFile("paper1.pdf", SAMPLE_PDF_BYTES)], []],
        ):
            at.run()

        key_before_clear = at.session_state["uploader_key"]
        clear_buttons = [b for b in at.button if b.label == "Clear All Uploaded Papers"]
        assert len(clear_buttons) == 1

        with patch("streamlit.file_uploader", return_value=[]):
            clear_buttons[0].click().run()

        assert not at.exception
        assert len(at.session_state["uploaded_papers"]) == 0
        assert at.session_state["uploader_key"] == key_before_clear + 1
        assert not (tmp_path / "paper1.pdf").exists()


def test_app_rejects_scanned_pdf_and_extracts_valid_pages(tmp_path: Path):
    class FakeUploadedFile:
        def __init__(self, name: str, data: bytes):
            self.name = name
            self._data = data

        def getvalue(self) -> bytes:
            return self._data

    with patch("config.UPLOAD_DIR", tmp_path):
        at = AppTest.from_file(APP_PATH, default_timeout=10)
        at.run()
        at.sidebar.radio(key="nav_section").set_value("Upload Research Papers").run()

        # Upload scanned PDF first -> rejected cleanly
        with patch(
            "streamlit.file_uploader",
            side_effect=[[FakeUploadedFile("scanned.pdf", SCANNED_PDF_BYTES)], []],
        ):
            at.run()

        assert not at.exception
        assert len(at.session_state["uploaded_papers"]) == 0
        assert not (tmp_path / "scanned.pdf").exists()
        assert any("OCR is not supported" in e.value for e in at.error)

        # Upload valid PDF -> extracted pages & chunks synced
        with patch(
            "streamlit.file_uploader",
            side_effect=[[FakeUploadedFile("valid.pdf", SAMPLE_PDF_BYTES)], []],
        ):
            at.run()

        assert not at.exception
        assert len(at.session_state["uploaded_papers"]) == 1
        assert len(at.session_state["extracted_pages"]) == 1
        assert at.session_state["extracted_pages"][0]["page_number"] == 1
        assert len(at.session_state["text_chunks"]) == 1
        assert at.session_state["text_chunks"][0]["paper_name"] == "valid.pdf"
