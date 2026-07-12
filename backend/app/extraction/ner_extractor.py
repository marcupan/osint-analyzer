"""Named entity recognition using spaCy."""

from collections import Counter
from uuid import UUID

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
    """Run spaCy NER and return deduplicated, salience-scored entities.

    Salience is the entity's share of all mentions in the document, so a name
    repeated often outranks an incidental one. Entities are deduplicated by
    normalized form within this document; cross-document merging is the graph's job.
    """

    nlp = get_nlp()
    doc = nlp(text)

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
