"""Generates structured AnalysisReport from retrieved context using an LLM."""

from typing import Any

from app.models.report import AnalysisReport


async def generate_report(
    query: str,
    chunks: list[dict[str, Any]],
    entities: list[str],
) -> AnalysisReport:
    """Call the LLM with a structured prompt and parse the response.

    Uses LangChain's structured output (with_structured_output) to
    guarantee the response matches the AnalysisReport schema — no manual
    JSON parsing required.
    """
    # TODO: Task 20
    raise NotImplementedError
