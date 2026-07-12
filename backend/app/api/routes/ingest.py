from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, UploadFile

from app.api.deps import get_http_client
from app.core.config import settings
from app.ingestion.pdf_reader import extract_pdf_text
from app.ingestion.rss_reader import fetch_rss_feed
from app.ingestion.text_cleaner import chunk_text, clean_text
from app.ingestion.url_scraper import scrape_url
from app.models.document import (
    Document,
    IngestedDoc,
    IngestRequest,
    IngestResponse,
    SourceType,
)

router = APIRouter()

# Pooled HTTP client, injected so tests can swap in a MockTransport client.
HttpClient = Annotated[httpx.AsyncClient, Depends(get_http_client)]


def _process_document(doc: Document) -> IngestedDoc:
    """Clean and chunk one document. Persistence (embed + graph) lands in slice 7."""

    cleaned = clean_text(doc.raw_content)
    chunks = chunk_text(cleaned, settings.chunk_size, settings.chunk_overlap)

    return IngestedDoc(document_id=doc.id, title=doc.title, chunk_count=len(chunks))


async def _collect_documents(request: IngestRequest, client: httpx.AsyncClient) -> list[Document]:
    """Turn a single ingest request into one or more source documents."""

    try:
        if request.source_type == SourceType.URL:
            title, text = await scrape_url(request.source, client=client)

            return [
                Document(
                    source_type=SourceType.URL,
                    source_uri=request.source,
                    title=title or request.title,
                    raw_content=text,
                )
            ]

        if request.source_type == SourceType.TEXT:
            return [
                Document(
                    source_type=SourceType.TEXT,
                    source_uri="inline",
                    title=request.title,
                    raw_content=request.source,
                )
            ]

        if request.source_type == SourceType.RSS:
            docs = await fetch_rss_feed(request.source, client=client)
            if not docs:
                raise HTTPException(status_code=422, detail="RSS feed returned no entries")
            return docs

    except ValueError as exc:  # SSRF guard rejected the URL scheme
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except httpx.HTTPError as exc:  # source unreachable or returned non-2xx
        raise HTTPException(status_code=502, detail=f"Failed to fetch source: {exc}") from exc

    raise HTTPException(status_code=422, detail="Use /ingest/pdf for PDF uploads")


def _respond(source_type: SourceType, documents: list[Document]) -> IngestResponse:
    ingested = [_process_document(doc) for doc in documents]
    return IngestResponse(
        source_type=source_type,
        documents=ingested,
        total_chunks=sum(d.chunk_count for d in ingested),
    )


@router.post("/", response_model=IngestResponse)
async def ingest_source(request: IngestRequest, client: HttpClient) -> IngestResponse:
    documents = await _collect_documents(request, client)

    return _respond(request.source_type, documents)


@router.post("/pdf", response_model=IngestResponse)
async def ingest_pdf(file: UploadFile) -> IngestResponse:
    pdf_bytes = await file.read()
    text = extract_pdf_text(pdf_bytes)
    doc = Document(
        source_type=SourceType.PDF,
        source_uri=file.filename or "upload.pdf",
        title=file.filename or "PDF Upload",
        raw_content=text,
    )

    return _respond(SourceType.PDF, [doc])
