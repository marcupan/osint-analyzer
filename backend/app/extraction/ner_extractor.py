"""Named entity recognition using spaCy."""

from uuid import UUID

from app.models.entity import Entity


def extract_entities(text: str, document_id: UUID) -> list[Entity]:
    """Run spaCy NER on text and return typed Entity objects.

    Loads the spaCy model once at module level (lazy singleton) to avoid
    repeated disk I/O on every request.
    """
    # TODO: Task 9
    raise NotImplementedError
