from uuid import uuid4

from app.extraction.ner_extractor import extract_entities
from app.models.entity import EntityType


def test_extracts_org_gpe_date() -> None:
    entities = extract_entities("NATO deployed forces in Poland in 2022.", uuid4())
    types = {e.entity_type for e in entities}
    assert EntityType.ORG in types  # NATO
    assert EntityType.GPE in types  # Poland
    assert EntityType.DATE in types  # 2022


def test_entities_carry_document_id() -> None:
    doc_id = uuid4()
    entities = extract_entities("NATO deployed forces in Poland.", doc_id)
    assert entities
    assert all(e.document_id == doc_id for e in entities)


def test_dedup_and_salience() -> None:
    # 4 raw mentions (Russia x2, Ukraine x2) → deduped to 2 unique entities.
    text = "Russia attacked Ukraine. Russia was condemned. Ukraine resisted."
    entities = extract_entities(text, uuid4())
    normalized = [e.normalized for e in entities]

    assert len(entities) == 2
    assert len(entities) == len(set(normalized))  # no duplicates
    assert {"russia", "ukraine"} <= set(normalized)
    for e in entities:
        assert 0.0 <= e.salience <= 1.0
    russia = next(e for e in entities if e.normalized == "russia")
    assert russia.salience == 0.5  # 2 of 4 mentions


def test_empty_text_returns_no_entities() -> None:
    assert extract_entities("", uuid4()) == []
