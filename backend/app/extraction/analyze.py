"""Single-pass document analysis — parse once, extract entities + relations."""

from uuid import UUID

from app.extraction._nlp import get_nlp
from app.extraction.ner_extractor import entities_from_doc
from app.extraction.relation_extractor import relations_from_doc
from app.models.entity import Entity, Relation


def analyze(text: str, document_id: UUID) -> tuple[list[Entity], list[Relation]]:
    """Run spaCy once, then derive entities and their co-occurrence relations.

    Cheaper than calling `extract_entities` + `extract_relations`, which would
    parse the same text twice.
    """

    doc = get_nlp()(text)
    entities = entities_from_doc(doc, document_id)
    relations = relations_from_doc(doc, entities, document_id)

    return entities, relations
