"""Relation extraction — sentence-level co-occurrence between entities."""

from uuid import UUID

from app.extraction._nlp import get_nlp, normalize
from app.models.entity import Entity, Relation


def extract_relations(
    text: str,
    entities: list[Entity],
    document_id: UUID,
) -> list[Relation]:
    """Link entities that co-occur in the same sentence.

    Reparses the text for precise sentence boundaries, then pairs the entities
    present in each sentence. `co_occurs` is symmetric — the source/target order
    is just the order entities appear in the sentence.
    """

    if len(entities) < 2:
        return []

    by_norm = {e.normalized: e for e in entities}
    nlp = get_nlp()
    doc = nlp(text)

    relations: list[Relation] = []

    for sent in doc.sents:
        present: list[Entity] = []
        seen: set[str] = set()

        for ent in sent.ents:
            key = normalize(ent.text)
            if key in by_norm and key not in seen:
                seen.add(key)
                present.append(by_norm[key])

        for i, source in enumerate(present):
            for target in present[i + 1 :]:
                relations.append(
                    Relation(
                        document_id=document_id,
                        source_entity_id=source.id,
                        target_entity_id=target.id,
                        relation_type="co_occurs",
                        sentence=sent.text,
                    )
                )

    return relations
