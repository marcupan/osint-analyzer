from fastapi import APIRouter

from app.models.report import AnalysisReport, ReportRequest

router = APIRouter()


@router.post("/", response_model=AnalysisReport)
async def generate_report(request: ReportRequest) -> AnalysisReport:
    # TODO: Task 19-21 — LangGraph agent → report
    raise NotImplementedError
