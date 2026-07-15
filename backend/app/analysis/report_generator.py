"""Assemble an AnalysisReport: the LLM writes the body, we attach grounded citations."""

from app.analysis.llm import ReportLLM
from app.models.report import AnalysisReport, Citation
from app.search.vector_store import SearchHit


def _format_context(hits: list[SearchHit]) -> str:
    return "\n\n".join(
        f"[source: {hit.metadata.get('source_uri', 'unknown')}]\n{hit.document}" for hit in hits
    )


def generate_report(query: str, hits: list[SearchHit], llm: ReportLLM) -> AnalysisReport:
    """Run the LLM over retrieved sources, then attach citations from those sources.

    Citations are built from the actual hits — not the LLM — so every cited source
    is real and traceable, even if the model's prose drifts.
    """

    body = llm.analyze(query, _format_context(hits))
    citations = [
        Citation(
            document_id=hit.metadata.get("document_id", ""),
            source_uri=hit.metadata.get("source_uri", ""),
            excerpt=hit.document[:200],
        )
        for hit in hits
    ]

    return AnalysisReport(
        query=query,
        summary=body.summary,
        key_entities=body.key_entities,
        timeline_events=body.timeline_events,
        citations=citations,
    )
