from typing import Any

from fastapi import APIRouter

from app.graph.knowledge_graph import knowledge_graph
from app.graph.timeline import build_timeline

router = APIRouter()


@router.get("/")
async def get_graph() -> dict[str, Any]:
    return knowledge_graph.to_json()


@router.get("/timeline")
async def get_timeline() -> list[dict[str, Any]]:
    return build_timeline(knowledge_graph.to_json())
