"""Text normalization and sentence-aware chunking.

This is the ingestion layer's framework-free entry point — deliberately no
LangChain, so ingestion stays decoupled from the analysis stack.
"""

import re

# Control chars to strip, while keeping \t (\x09), \n (\x0a), \r (\x0d).
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
# Sentence boundary: whitespace right after .!? OR any run of newlines.
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+|\n+")


def clean_text(raw: str) -> str:
    """Normalize raw source text: drop control chars, collapse whitespace,
    keep paragraph breaks intact."""

    text = _CONTROL_CHARS.sub("", raw)
    text = re.sub(r"\r\n?", "\n", text)  # CRLF / lone CR → LF
    text = re.sub(r"[ \t]+", " ", text)  # collapse spaces & tabs to one space
    text = re.sub(r" *\n *", "\n", text)  # trim spaces hugging line breaks
    text = re.sub(r"\n{3,}", "\n\n", text)  # collapse blank-line runs to one blank

    return text.strip()


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks without cutting sentences.

    Sentences are packed up to `chunk_size` chars; each new chunk re-includes
    trailing sentences up to `overlap` chars so context spans the boundary. A
    single sentence longer than `chunk_size` falls back to a hard char split.
    """

    sentences = _split_sentences(text)
    chunks: list[str] = []
    current: list[str] = []

    for sentence in sentences:
        if len(sentence) > chunk_size:
            if current:
                chunks.append(" ".join(current))
                current = []
            chunks.extend(_hard_split(sentence, chunk_size, overlap))
            continue

        if current and len(" ".join([*current, sentence])) > chunk_size:
            chunks.append(" ".join(current))
            current = _overlap_tail(current, overlap)

        current.append(sentence)

    if current:
        chunks.append(" ".join(current))
    return chunks


def _split_sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENTENCE_BOUNDARY.split(text) if s.strip()]


def _overlap_tail(sentences: list[str], overlap: int) -> list[str]:
    """Trailing sentences whose joined length stays within `overlap` chars."""
    tail: list[str] = []
    length = 0
    for sentence in reversed(sentences):
        addition = len(sentence) + (1 if tail else 0)
        if length + addition > overlap:
            break
        tail.insert(0, sentence)
        length += addition
    return tail


def _hard_split(sentence: str, chunk_size: int, overlap: int) -> list[str]:
    """Character-window fallback for a sentence longer than the budget."""
    step = max(1, chunk_size - overlap)
    return [sentence[i : i + chunk_size] for i in range(0, len(sentence), step)]
