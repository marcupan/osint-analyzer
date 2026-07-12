from uuid import UUID, uuid4

import pytest

from app.graph.knowledge_graph import KnowledgeGraph
from app.models.entity import Entity, EntityType, Relation


def _entity(text: str, doc_id: UUID, salience: float = 0.5) -> Entity:
    return Entity(
        document_id=doc_id,
        text=text,
        normalized=text.lower(),
        entity_type=EntityType.ORG,
        salience=salience,
    )


def test_add_entities_creates_nodes() -> None:
    g = KnowledgeGraph()
    doc_id = uuid4()
    g.add_entities([_entity("NATO", doc_id), _entity("Ukraine", doc_id)])
    ids = {n["id"] for n in g.to_json()["nodes"]}
    assert {"nato", "ukraine"} <= ids


def test_salience_accumulates_across_documents() -> None:
    g = KnowledgeGraph()
    g.add_entities([_entity("NATO", uuid4(), salience=0.3)])
    g.add_entities([_entity("NATO", uuid4(), salience=0.4)])  # same entity, another doc
    nodes = {n["id"]: n for n in g.to_json()["nodes"]}
    assert len(nodes) == 1  # merged into one node
    assert nodes["nato"]["salience"] == pytest.approx(0.7)


def test_add_relations_creates_weighted_edges() -> None:
    g = KnowledgeGraph()
    doc_id = uuid4()
    e1, e2 = _entity("NATO", doc_id), _entity("Poland", doc_id)
    g.add_entities([e1, e2])
    rel = Relation(
        document_id=doc_id,
        source_entity_id=e1.id,
        target_entity_id=e2.id,
        relation_type="co_occurs",
        sentence="NATO in Poland",
    )
    g.add_relations([rel, rel])  # same pair twice → weight 2
    edges = g.to_json()["edges"]
    assert len(edges) == 1
    assert edges[0]["weight"] == 2
