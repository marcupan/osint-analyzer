from pydantic import BaseModel, Field

# Upper bound on retrieved chunks — mirrors report.MAX_SOURCES so a client
# cannot request an unbounded result set.
MAX_TOP_K = 50


class SearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=5, ge=1, le=MAX_TOP_K)


class SearchResult(BaseModel):
    document_id: str
    source_uri: str
    excerpt: str
    score: float
