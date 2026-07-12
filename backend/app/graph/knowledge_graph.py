"""In-memory knowledge graph built on networkx.

Each node is a normalized entity label. Nodes and edges accumulate across all
ingested documents, so the graph is a corpus-wide view. Serialized to node-link
JSON for the frontend.
"""

from typing import Any

import networkx as nx

from app.models.entity import Entity, Relation


class KnowledgeGraph:
    """Accumulates entities and relations across ingested documents."""

    def __init__(self) -> None:
        self._graph: nx.DiGraph[str] = nx.DiGraph()
        # Entity UUID (as str) → normalized label, so relations resolve to nodes.
        self._id_to_label: dict[str, str] = {}

    def add_entities(self, entities: list[Entity]) -> None:
        for entity in entities:
            label = entity.normalized
            self._id_to_label[str(entity.id)] = label

            if label in self._graph:
                # Same entity seen in another document → accumulate importance.
                self._graph.nodes[label]["salience"] += entity.salience
            else:
                self._graph.add_node(label, type=entity.entity_type.value, salience=entity.salience)

    def add_relations(self, relations: list[Relation]) -> None:
        for relation in relations:
            source = self._id_to_label.get(str(relation.source_entity_id))
            target = self._id_to_label.get(str(relation.target_entity_id))

            if source is None or target is None:
                continue
            if self._graph.has_edge(source, target):
                self._graph[source][target]["weight"] += 1
            else:
                self._graph.add_edge(source, target, relation=relation.relation_type, weight=1)

    def to_json(self) -> dict[str, Any]:
        """Serialize to node-link format for the force-graph frontend."""

        nodes = [{"id": node, **self._graph.nodes[node]} for node in self._graph.nodes]
        edges = [{"source": u, "target": v, **self._graph[u][v]} for u, v in self._graph.edges]

        return {"nodes": nodes, "edges": edges}


# Module-level singleton — accumulates the whole corpus across requests.
knowledge_graph = KnowledgeGraph()
