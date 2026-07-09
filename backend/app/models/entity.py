from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class EntityType(StrEnum):
    PERSON = "PERSON"
    ORG = "ORG"
    GPE = "GPE"  # Geopolitical entity (country, city)
    LOC = "LOC"  # Non-GPE location
    EVENT = "EVENT"
    DATE = "DATE"
    MISC = "MISC"


class Entity(BaseModel):
    """Named entity extracted from a document chunk."""

    id: UUID = Field(default_factory=uuid4)
    document_id: UUID
    text: str  # Surface form, e.g. "Ukrainian Armed Forces"
    normalized: str  # Lowercased/normalized, used as graph node key
    entity_type: EntityType
    salience: float = 0.0  # Frequency-based importance score [0, 1]


class Relation(BaseModel):
    """Directed relation between two entities."""

    id: UUID = Field(default_factory=uuid4)
    document_id: UUID
    source_entity_id: UUID
    target_entity_id: UUID
    relation_type: str  # e.g. "located_in", "affiliated_with"
    sentence: str  # Evidence sentence from the document
