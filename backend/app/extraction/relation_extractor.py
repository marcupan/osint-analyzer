"""Relation extraction between co-occurring entities."""

from uuid import UUID

from app.models.entity import Entity, Relation


def extract_relations(
    text: str,
    entities: list[Entity],
    document_id: UUID,
) -> list[Relation]:
    """Extract directed relations between entities in the same sentence.

    Uses dependency parsing (spaCy) to find subject-verb-object patterns.
    Falls back to co-occurrence within a sentence window if no syntactic
    path exists.
    """
    # TODO: Task 10
    raise NotImplementedError
