"""Shared spaCy pipeline — loaded once, reused by NER and relation extraction."""

import spacy
from spacy.language import Language

from app.core.config import settings

# Loaded once on first use — the model is ~50MB and slow to load.
_nlp: Language | None = None


def get_nlp() -> Language:
    """Return the spaCy model, loading it lazily on first use."""
    global _nlp
    if _nlp is None:
        _nlp = spacy.load(settings.spacy_model)
    return _nlp


def normalize(text: str) -> str:
    """Canonical key form for an entity surface string (graph node key)."""
    return text.lower().strip()
