"""Extracts text from PDF files using pdfplumber."""


def extract_pdf_text(pdf_bytes: bytes) -> str:
    """Return full text extracted from a PDF binary.

    pdfplumber handles multi-column layouts better than PyPDF2.
    Falls back gracefully on pages with no text layer.
    """
    # TODO: Task 5
    raise NotImplementedError
