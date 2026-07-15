from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool

from app.analysis.agent import run_analysis
from app.analysis.llm import ReportLLM
from app.api.deps import get_report_llm, get_vector_store
from app.models.report import AnalysisReport, ReportRequest
from app.search.vector_store import VectorStore

router = APIRouter()

Store = Annotated[VectorStore, Depends(get_vector_store)]
LLM = Annotated[ReportLLM, Depends(get_report_llm)]


@router.post("/", response_model=AnalysisReport)
async def create_report(request: ReportRequest, store: Store, llm: LLM) -> AnalysisReport:
    # Retrieval + LLM call are sync/blocking → run off the event loop.
    return await run_in_threadpool(run_analysis, request.query, request.max_sources, store, llm)
