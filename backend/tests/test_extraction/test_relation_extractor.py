from uuid import uuid4

from app.extraction.ner_extractor import extract_entities
from app.extraction.relation_extractor import extract_relations


def test_relations_link_co_occurring_entities() -> None:
    text = "NATO deployed forces in Poland."
    doc_id = uuid4()
    entities = extract_entities(text, doc_id)
    relations = extract_relations(text, entities, doc_id)
    assert relations  # NATO and Poland share a sentence
    assert all(r.relation_type == "co_occurs" for r in relations)


def test_relations_reference_valid_entity_ids() -> None:
    text = "Russia attacked Ukraine in 2022."
    doc_id = uuid4()
    entities = extract_entities(text, doc_id)
    ids = {e.id for e in entities}
    relations = extract_relations(text, entities, doc_id)
    for r in relations:
        assert r.source_entity_id in ids
        assert r.target_entity_id in ids


def test_no_relations_with_fewer_than_two_entities() -> None:
    doc_id = uuid4()
    entities = extract_entities("NATO.", doc_id)
    assert extract_relations("NATO.", entities, doc_id) == []
