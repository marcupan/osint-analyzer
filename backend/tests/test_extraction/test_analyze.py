from uuid import uuid4

from app.extraction.analyze import analyze


def test_analyze_returns_entities_and_relations() -> None:
    entities, relations = analyze("NATO deployed forces in Poland.", uuid4())
    assert len(entities) >= 2  # NATO, Poland
    assert relations  # they co-occur in one sentence
    assert all(r.relation_type == "co_occurs" for r in relations)


def test_analyze_relations_reference_extracted_entities() -> None:
    entities, relations = analyze("Russia attacked Ukraine in 2022.", uuid4())
    ids = {e.id for e in entities}
    for r in relations:
        assert r.source_entity_id in ids
        assert r.target_entity_id in ids
