from fastapi import APIRouter, UploadFile

from app.models.document import IngestRequest, IngestResponse

router = APIRouter()


@router.post("/", response_model=IngestResponse)
async def ingest_source(request: IngestRequest) -> IngestResponse:
    # TODO: Task 4-7 — implement ingestion pipeline
    raise NotImplementedError


@router.post("/pdf", response_model=IngestResponse)
async def ingest_pdf(file: UploadFile) -> IngestResponse:
    # TODO: Task 5 — PDF ingestion
    raise NotImplementedError
