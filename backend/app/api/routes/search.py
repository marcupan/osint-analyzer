from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5


class SearchResult(BaseModel):
    document_id: str
    source_uri: str
    excerpt: str
    score: float


@router.post("/", response_model=list[SearchResult])
async def semantic_search(request: SearchRequest) -> list[SearchResult]:
    # TODO: Task 15-17 — implement vector search
    raise NotImplementedError
