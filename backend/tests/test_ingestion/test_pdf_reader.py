from app.ingestion.pdf_reader import extract_pdf_text


def test_extract_pdf_text_reads_content(sample_pdf_bytes: bytes) -> None:
    text = extract_pdf_text(sample_pdf_bytes)
    assert "Hello OSINT" in text
    assert isinstance(text, str)
