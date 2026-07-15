from datetime import UTC, datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

# Bound on how many sources a single report may retrieve — keeps the request
# cheap and prevents a client from asking for an unbounded top_k.
MAX_SOURCES = 50


class Citation(BaseModel):
    document_id: str  # str: comes from vector-store metadata, not an internal UUID
    source_uri: str
    excerpt: str  # short relevant passage


class ReportBody(BaseModel):
    """The LLM-authored part of a report — citations are attached separately."""

    summary: str
    key_entities: list[str]
    timeline_events: list[dict[str, str]]  # [{"date": "...", "event": "..."}]


class AnalysisReport(BaseModel):
    """AI-generated analysis report with grounded citations and a decision log."""

    id: UUID = Field(default_factory=uuid4)
    query: str
    summary: str
    key_entities: list[str]
    timeline_events: list[dict[str, str]]
    citations: list[Citation]
    decision_log: list[str] = Field(default_factory=list)  # what the agent did, step by step
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ReportRequest(BaseModel):
    query: str
    max_sources: int = Field(default=5, ge=1, le=MAX_SOURCES)
