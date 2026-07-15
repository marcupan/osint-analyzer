from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.deps import get_knowledge_graph
from app.graph.knowledge_graph import KnowledgeGraph
from app.graph.timeline import build_timeline

router = APIRouter()

# Injected so the route depends on the seam, not the module global — tests can
# override it with a fresh graph (consistent with the ingest route).
Graph = Annotated[KnowledgeGraph, Depends(get_knowledge_graph)]


@router.get("/")
async def get_graph(graph: Graph) -> dict[str, Any]:
    return graph.to_json()


@router.get("/timeline")
async def get_timeline(graph: Graph) -> list[dict[str, Any]]:
    return build_timeline(graph.to_json())
