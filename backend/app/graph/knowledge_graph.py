"""In-memory knowledge graph built on networkx.

Each node is a normalized entity label. Each edge carries a list of
relation types extracted from documents. The graph is serialized to
a node-link JSON format for the frontend.
"""

from typing import Any

import networkx as nx

from app.models.entity import Entity, Relation


class KnowledgeGraph:
    """Accumulates entities and relations across ingested documents."""

    def __init__(self) -> None:
        self._graph: nx.DiGraph[str] = nx.DiGraph()

    def add_entities(self, entities: list[Entity]) -> None:
        # TODO: Task 12
        raise NotImplementedError

    def add_relations(self, relations: list[Relation]) -> None:
        # TODO: Task 12
        raise NotImplementedError

    def to_json(self) -> dict[str, Any]:
        """Serialize to node-link format for the React graph component."""
        # TODO: Task 12
        raise NotImplementedError


# Module-level singleton — shared across request handlers
knowledge_graph = KnowledgeGraph()
