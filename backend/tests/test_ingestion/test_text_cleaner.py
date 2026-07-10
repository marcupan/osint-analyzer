from app.ingestion.text_cleaner import chunk_text, clean_text

# --- clean_text -----------------------------------------------------------


def test_clean_text_collapses_horizontal_whitespace() -> None:
    assert clean_text("Hello   world\t!") == "Hello world !"


def test_clean_text_preserves_paragraph_breaks() -> None:
    assert clean_text("Para one.\n\n\n\nPara two.") == "Para one.\n\nPara two."


def test_clean_text_removes_control_chars() -> None:
    assert clean_text("Hello\x00\x07world") == "Helloworld"


def test_clean_text_strips_and_normalizes_crlf() -> None:
    assert clean_text("  line one\r\nline two  ") == "line one\nline two"


# --- chunk_text -----------------------------------------------------------


def test_chunk_empty_text_returns_empty_list() -> None:
    assert chunk_text("") == []


def test_chunk_respects_size_bound() -> None:
    text = ("word " * 500).strip()  # 2499 chars, no sentence boundaries
    chunks = chunk_text(text, chunk_size=1000, overlap=200)
    assert chunks
    assert all(len(c) <= 1000 + 200 for c in chunks)


def test_chunk_keeps_sentences_intact() -> None:
    text = "First sentence here. Second sentence here. Third one now."
    chunks = chunk_text(text, chunk_size=30, overlap=10)
    # Every chunk is whole sentences joined → it ends on sentence punctuation.
    assert all(c.endswith((".", "!", "?")) for c in chunks)


def test_chunk_overlaps_by_sentences() -> None:
    text = "Alpha one. Bravo two. Charlie three. Delta four."
    chunks = chunk_text(text, chunk_size=25, overlap=15)
    assert len(chunks) >= 2
    # The boundary sentence appears at the end of one chunk and start of the next.
    assert "Bravo two." in chunks[0] and "Bravo two." in chunks[1]


def test_chunk_hard_splits_oversized_sentence() -> None:
    text = "x" * 2500  # one "sentence", longer than the budget
    chunks = chunk_text(text, chunk_size=1000, overlap=200)
    assert len(chunks) > 1
    assert all(len(c) <= 1000 for c in chunks)  # hard split respects chunk_size exactly
