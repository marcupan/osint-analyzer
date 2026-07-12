"""Named entity recognition using spaCy."""

from collections import Counter
from uuid import UUID

import spacy
from spacy.language import Language

from app.core.config import settings
from app.models.entity import Entity, EntityType

# spaCy label → our EntityType; anything unmapped falls back to MISC.
_SPACY_TYPE_MAP = {
    "PERSON": EntityType.PERSON,
    "ORG": EntityType.ORG,
    "GPE": EntityType.GPE,
    "LOC": EntityType.LOC,
    "EVENT": EntityType.EVENT,
    "DATE": EntityType.DATE,
}

# Loaded once on first use — the model is ~50MB and slow to load.
_nlp: Language | None = None


def _get_nlp() -> Language:
    global _nlp

    if _nlp is None:
        _nlp = spacy.load(settings.spacy_model)

    return _nlp


def _normalize(text: str) -> str:
    return text.lower().strip()


def extract_entities(text: str, document_id: UUID) -> list[Entity]:
    """Run spaCy NER and return deduplicated, salience-scored entities.

    Salience is the entity's share of all mentions in the document, so a name
    repeated often outranks an incidental one. Entities are deduplicated by
    normalized form within this document; cross-document merging is the graph's job.
    """

    nlp = _get_nlp()
    doc = nlp(text)

    counts: Counter[str] = Counter(_normalize(ent.text) for ent in doc.ents)
    total = sum(counts.values()) or 1

    seen: set[str] = set()
    entities: list[Entity] = []

    for ent in doc.ents:
        normalized = _normalize(ent.text)

        if normalized in seen:
            continue

        seen.add(normalized)
        entities.append(
            Entity(
                document_id=document_id,
                text=ent.text,
                normalized=normalized,
                entity_type=_SPACY_TYPE_MAP.get(ent.label_, EntityType.MISC),
                salience=counts[normalized] / total,
            )
        )

    return entities
