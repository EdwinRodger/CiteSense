"""
modules/pdf_processor.py — Page-by-page PDF text extraction using PyMuPDF.

Extracts text from uploaded research paper PDFs while strictly preserving
1-indexed page numbers from the PDF itself. Detects and reports empty pages,
scanned PDFs (no extractable text), password-protected PDFs, and corrupted files.
"""

from pathlib import Path
from typing import Dict, List, Optional, Union

import pymupdf


LARGE_PDF_PAGE_THRESHOLD = 100


def clean_page_text(raw_text: str) -> str:
    """Normalize line endings and trim redundant whitespace while keeping structure."""
    if not raw_text:
        return ""
    lines = [line.strip() for line in raw_text.splitlines()]
    # Collapse consecutive blank lines to a single blank line
    cleaned_lines: List[str] = []
    previous_blank = False
    for line in lines:
        if not line:
            if not previous_blank and cleaned_lines:
                cleaned_lines.append("")
            previous_blank = True
        else:
            cleaned_lines.append(line)
            previous_blank = False
    return "\n".join(cleaned_lines).strip()


def extract_text_from_pdf(
    file_path: Union[str, Path],
    paper_name: Optional[str] = None,
) -> Dict:
    """
    Extract text page by page from a single PDF file using PyMuPDF.

    Args:
        file_path: Path to the PDF file on disk.
        paper_name: Display filename to attach as metadata (defaults to file basename).

    Returns:
        Dictionary with extraction status, 1-indexed page records, empty page
        numbers, warnings, and any user-friendly error message.
    """
    path = Path(file_path)
    resolved_name = paper_name or path.name

    result: Dict = {
        "paper_name": resolved_name,
        "file_path": str(path),
        "success": False,
        "total_pages": 0,
        "pages": [],
        "empty_pages": [],
        "is_scanned": False,
        "warnings": [],
        "error": None,
    }

    if not path.exists() or not path.is_file():
        result["error"] = f"File not found: '{resolved_name}'."
        return result

    doc = None
    try:
        doc = pymupdf.open(path)

        if doc.needs_pass:
            # Some PDFs have an owner password but allow opening with an empty user password
            authenticated = doc.authenticate("")
            if not authenticated:
                result["error"] = (
                    f"'{resolved_name}' is password-protected and cannot be read. "
                    "Please upload an unlocked PDF."
                )
                return result

        total_pages = len(doc)
        result["total_pages"] = total_pages

        if total_pages == 0:
            result["error"] = f"'{resolved_name}' contains 0 pages."
            return result

        if total_pages > LARGE_PDF_PAGE_THRESHOLD:
            result["warnings"].append(
                f"'{resolved_name}' is a large PDF ({total_pages} pages). "
                "Extraction and analysis may take extra time."
            )

        extracted_pages: List[Dict] = []
        empty_pages: List[int] = []

        for page_index in range(total_pages):
            # Convert 0-based PDF index to human-readable 1-based page number
            page_number = page_index + 1
            page = doc[page_index]
            raw_text = page.get_text("text")
            cleaned_text = clean_page_text(raw_text)

            if not cleaned_text:
                empty_pages.append(page_number)
                continue

            extracted_pages.append(
                {
                    "paper_name": resolved_name,
                    "page_number": page_number,
                    "text": cleaned_text,
                    "char_count": len(cleaned_text),
                }
            )

        result["pages"] = extracted_pages
        result["empty_pages"] = empty_pages

        if not extracted_pages:
            result["is_scanned"] = True
            result["error"] = (
                f"'{resolved_name}' appears to be a scanned PDF or contains no "
                "extractable text. OCR is not supported in the initial version."
            )
            return result

        if empty_pages:
            page_list = ", ".join(str(p) for p in empty_pages)
            result["warnings"].append(
                f"'{resolved_name}': skipped {len(empty_pages)} empty or image-only "
                f"page(s) (page {page_list})."
            )

        result["success"] = True
        return result

    except pymupdf.EmptyFileError:
        result["error"] = f"'{resolved_name}' is empty and cannot be read as a PDF."
        return result
    except (pymupdf.FileDataError, RuntimeError) as exc:
        result["error"] = (
            f"Could not extract text from '{resolved_name}'. The PDF may be "
            f"corrupted or invalid ({exc})."
        )
        return result
    except Exception as exc:
        result["error"] = f"Unexpected error reading '{resolved_name}': {exc}"
        return result
    finally:
        if doc is not None:
            doc.close()


def extract_multiple_pdfs(paper_records: List[Dict]) -> Dict:
    """
    Extract text from a list of uploaded paper metadata dicts.

    Each item in `paper_records` should contain `filename` and `path`.
    """
    results: List[Dict] = []
    all_pages: List[Dict] = []
    errors: List[str] = []
    warnings: List[str] = []

    for paper in paper_records:
        extraction = extract_text_from_pdf(
            file_path=paper["path"],
            paper_name=paper.get("filename"),
        )
        results.append(extraction)

        if extraction["success"]:
            all_pages.extend(extraction["pages"])
        elif extraction["error"]:
            errors.append(extraction["error"])

        warnings.extend(extraction["warnings"])

    return {
        "results": results,
        "all_pages": all_pages,
        "errors": errors,
        "warnings": warnings,
    }
