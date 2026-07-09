from datetime import UTC, datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class Citation(BaseModel):
    document_id: UUID
    source_uri: str
    excerpt: str  # Short relevant passage


class AnalysisReport(BaseModel):
    """AI-generated analysis report with citations."""

    id: UUID = Field(default_factory=uuid4)
    query: str
    summary: str
    key_entities: list[str]
    timeline_events: list[dict[str, str]]  # [{"date": "...", "event": "..."}]
    citations: list[Citation]
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ReportRequest(BaseModel):
    query: str
    document_ids: list[UUID] | None = None  # None = search all documents
    max_sources: int = 5
