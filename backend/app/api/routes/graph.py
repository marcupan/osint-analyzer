from typing import Any

from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def get_graph() -> dict[str, Any]:
    # TODO: Task 12-14 — return serialized knowledge graph
    raise NotImplementedError


@router.get("/timeline")
async def get_timeline() -> list[dict[str, Any]]:
    # TODO: Task 13 — return chronological events
    raise NotImplementedError
