"""LLM seam for report generation: a stub for offline/tests, OpenAI for real runs."""

from typing import Protocol

from pydantic import SecretStr

from app.core.config import settings
from app.models.report import ReportBody

_SYSTEM_PROMPT = (
    "You are an OSINT analyst. Given a query and source excerpts, write a concise, "
    "factual intelligence summary, list the key entities, and extract dated timeline "
    "events. Ground every claim in the provided sources; do not invent facts."
)


class ReportLLM(Protocol):
    """Anything that turns a query + source context into a ReportBody."""

    def analyze(self, query: str, context: str) -> ReportBody: ...


class StubReportLLM:
    """Deterministic, offline report — no API key needed (default when none set)."""

    def analyze(self, query: str, context: str) -> ReportBody:
        sources = context.count("[source:")
        preview = " ".join(context.split())[:140]
        summary = f"Stub analysis for '{query}' over {sources} source(s): {preview}"

        return ReportBody(summary=summary, key_entities=[], timeline_events=[])


class OpenAIReportLLM:
    """Real analysis via OpenAI structured output."""

    def analyze(self, query: str, context: str) -> ReportBody:
        # Imported lazily so the (heavy) OpenAI stack loads only when actually used.
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(model="gpt-4o-mini", api_key=SecretStr(settings.openai_api_key))
        result = llm.with_structured_output(ReportBody).invoke(
            [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": f"Query: {query}\n\nSources:\n{context}"},
            ]
        )

        return ReportBody.model_validate(result)


def default_report_llm() -> ReportLLM:
    """OpenAI when a key is configured; otherwise the offline stub."""
    
    if settings.openai_api_key:
        return OpenAIReportLLM()
    
    return StubReportLLM()
