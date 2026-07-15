from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_vector_store
from app.models.search import SearchRequest, SearchResult
from app.search.semantic_search import search
from app.search.vector_store import VectorStore

router = APIRouter()

Store = Annotated[VectorStore, Depends(get_vector_store)]


@router.post("/", response_model=list[SearchResult])
async def semantic_search(request: SearchRequest, store: Store) -> list[SearchResult]:
    return search(request.query, request.top_k, store)
