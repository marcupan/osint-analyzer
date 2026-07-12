from app.ingestion._html import html_to_text


def test_html_to_text_strips_tags() -> None:
    assert html_to_text("<p>Hello <b>world</b></p>") == "Hello world"


def test_html_to_text_plain_passthrough() -> None:
    assert html_to_text("Just plain text.") == "Just plain text."
