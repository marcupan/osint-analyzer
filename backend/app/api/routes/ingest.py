from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

from app.api.deps import get_http_client, get_knowledge_graph, get_vector_store
from app.graph.knowledge_graph import KnowledgeGraph
from app.ingestion.pdf_reader import extract_pdf_text
from app.ingestion.rss_reader import fetch_rss_feed
from app.ingestion.url_scraper import scrape_url
from app.models.document import Document, IngestRequest, IngestResponse, SourceType
from app.pipeline import process_document
from app.search.vector_store import VectorStore

router = APIRouter()

# Injected dependencies — tests swap these for fakes (mock client, fresh graph, fake store).
HttpClient = Annotated[httpx.AsyncClient, Depends(get_http_client)]
Graph = Annotated[KnowledgeGraph, Depends(get_knowledge_graph)]
Store = Annotated[VectorStore, Depends(get_vector_store)]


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


async def _process_all(
    source_type: SourceType,
    documents: list[Document],
    graph: KnowledgeGraph,
    store: VectorStore,
) -> IngestResponse:
    # NER + embedding are sync and CPU-bound → run off the event loop so ingest of
    # one document doesn't stall other requests.
    ingested = [await run_in_threadpool(process_document, doc, graph, store) for doc in documents]

    return IngestResponse(
        source_type=source_type,
        documents=ingested,
        total_chunks=sum(d.chunk_count for d in ingested),
    )


@router.post("/", response_model=IngestResponse)
async def ingest_source(
    request: IngestRequest, client: HttpClient, graph: Graph, store: Store
) -> IngestResponse:
    documents = await _collect_documents(request, client)

    return await _process_all(request.source_type, documents, graph, store)


@router.post("/pdf", response_model=IngestResponse)
async def ingest_pdf(file: UploadFile, graph: Graph, store: Store) -> IngestResponse:
    pdf_bytes = await file.read()
    try:
        text = await run_in_threadpool(extract_pdf_text, pdf_bytes)
    except Exception as exc:  # not a valid PDF → client error, not a 500
        raise HTTPException(status_code=400, detail=f"Could not read PDF: {exc}") from exc
    doc = Document(
        source_type=SourceType.PDF,
        source_uri=file.filename or "upload.pdf",
        title=file.filename or "PDF Upload",
        raw_content=text,
    )

    return await _process_all(SourceType.PDF, [doc], graph, store)
