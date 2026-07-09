"""Text normalization before NLP processing."""


def clean_text(raw: str) -> str:
    """Normalize whitespace, remove control characters, collapse blank lines."""
    # TODO: Task 7
    raise NotImplementedError


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks for embedding.

    Overlap ensures entities near chunk boundaries are captured in context.
    Splits on sentence boundaries where possible to preserve semantic units.
    """
    # TODO: Task 7
    raise NotImplementedError
