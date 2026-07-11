"""Extracts text from PDF files using pdfplumber."""

import io

import pdfplumber


def extract_pdf_text(pdf_bytes: bytes) -> str:
    """Return the full text of a PDF, page by page.

    Pages with no text layer (scanned images) yield None and contribute nothing —
    OCR is out of scope. Pages are joined with a blank line so downstream chunking
    can treat them as paragraph boundaries.
    """
    pages: list[str] = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
    return "\n\n".join(pages)
