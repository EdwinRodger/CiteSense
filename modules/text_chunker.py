"""
modules/text_chunker.py — Simple fixed-size text chunking with overlap.

Splits extracted page text into manageable chunks while strictly preserving
the source paper name and 1-indexed page number on every chunk.
"""

from typing import Dict, List, Optional

import config


def split_text_into_chunks(
    text: str,
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
) -> List[str]:
    """
    Split a page's text into overlapping character chunks.

    Tries to break at whitespace near the chunk boundary so words are not
    sliced awkwardly in the middle whenever possible.
    """
    size = config.CHUNK_SIZE if chunk_size is None else chunk_size
    overlap = config.CHUNK_OVERLAP if chunk_overlap is None else chunk_overlap

    if size <= 0:
        raise ValueError("chunk_size must be greater than 0.")
    if overlap < 0 or overlap >= size:
        raise ValueError("chunk_overlap must be >= 0 and less than chunk_size.")

    cleaned = text.strip()
    if not cleaned:
        return []

    if len(cleaned) <= size:
        return [cleaned]

    chunks: List[str] = []
    start = 0
    text_length = len(cleaned)

    while start < text_length:
        raw_end = min(start + size, text_length)
        end = raw_end

        # Prefer breaking on whitespace if we are not at the end of the text
        if raw_end < text_length:
            split_pos = cleaned.rfind(" ", start + size // 2, raw_end)
            if split_pos == -1:
                split_pos = cleaned.rfind("\n", start + size // 2, raw_end)
            if split_pos > start:
                end = split_pos

        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        # Advance by at least 1 character to guarantee loop termination
        next_start = end - overlap
        start = next_start if next_start > start else end

    return chunks


def chunk_extracted_pages(
    pages: List[Dict],
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None,
) -> List[Dict]:
    """
    Convert page-level extracted text dictionaries into chunk dictionaries.

    Each returned chunk keeps `paper_name` and `page_number` intact for
    source traceability in downstream RAG and claim extraction steps.
    """
    all_chunks: List[Dict] = []

    for page in pages:
        paper_name = page["paper_name"]
        page_number = page["page_number"]
        page_text = page.get("text", "")

        text_chunks = split_text_into_chunks(
            page_text,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        for chunk_index, chunk_text in enumerate(text_chunks, start=1):
            all_chunks.append(
                {
                    "chunk_id": f"{paper_name}::p{page_number}::c{chunk_index}",
                    "paper_name": paper_name,
                    "page_number": page_number,
                    "chunk_index": chunk_index,
                    "text": chunk_text,
                    "char_count": len(chunk_text),
                }
            )

    return all_chunks
