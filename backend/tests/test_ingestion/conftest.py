import pytest
from fpdf import FPDF


@pytest.fixture
def sample_pdf_bytes() -> bytes:
    """A minimal one-page PDF with known text, generated in-memory (no binary fixture)."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.cell(text="Hello OSINT report 2022")
    return bytes(pdf.output())
