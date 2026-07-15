"""Named entity recognition using spaCy."""

from collections import Counter
from uuid import UUID

from spacy.tokens import Doc

from app.extraction._nlp import get_nlp, normalize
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


def extract_entities(text: str, document_id: UUID) -> list[Entity]:
    """Run spaCy NER on text and return deduplicated, salience-scored entities."""

    return entities_from_doc(get_nlp()(text), document_id)


def entities_from_doc(doc: Doc, document_id: UUID) -> list[Entity]:
    """Extract entities from an already-parsed Doc.

    Split from `extract_entities` so `analyze` can reuse a single parse for both
    entities and relations. Salience is the entity's share of all mentions in the
    document; entities are deduplicated by normalized form within this document.
    """

    counts: Counter[str] = Counter(normalize(ent.text) for ent in doc.ents)
    total = sum(counts.values()) or 1

    seen: set[str] = set()
    entities: list[Entity] = []

    for ent in doc.ents:
        key = normalize(ent.text)

        if key in seen:
            continue

        seen.add(key)
        entities.append(
            Entity(
                document_id=document_id,
                text=ent.text,
                normalized=key,
                entity_type=_SPACY_TYPE_MAP.get(ent.label_, EntityType.MISC),
                salience=counts[key] / total,
            )
        )

    return entities
