from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class SourceType(StrEnum):
    URL = "url"
    PDF = "pdf"
    TEXT = "text"
    RSS = "rss"


class DocumentChunk(BaseModel):
    """Single text chunk produced by the ingestion pipeline."""

    id: UUID = Field(default_factory=uuid4)
    document_id: UUID
    content: str
    chunk_index: int
    # Populated after embedding
    embedding_id: str | None = None


class Document(BaseModel):
    """Ingested source document before chunking."""

    id: UUID = Field(default_factory=uuid4)
    source_type: SourceType
    source_uri: str  # URL, filename, or "inline"
    title: str = ""
    raw_content: str
    ingested_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, str] = Field(default_factory=dict)


class IngestRequest(BaseModel):
    source_type: SourceType
    # For URL / RSS: the endpoint. For TEXT: the raw content. For PDF: use multipart upload.
    source: str
    title: str = ""


class IngestedDoc(BaseModel):
    """Per-document result of an ingestion (one source can yield many, e.g. RSS)."""

    document_id: UUID
    title: str
    chunk_count: int
    entity_count: int


class IngestResponse(BaseModel):
    source_type: SourceType
    documents: list[IngestedDoc]
    total_chunks: int
