"""Contract tests for the shared Pydantic models."""

from app.models.document import Document, SourceType
from app.models.report import AnalysisReport


def test_document_timestamp_is_timezone_aware() -> None:
    doc = Document(source_type=SourceType.TEXT, source_uri="inline", raw_content="hello")
    # Timestamps must be tz-aware (UTC), not naive — safe for serialization/comparison.
    assert doc.ingested_at.tzinfo is not None


def test_report_timestamp_is_timezone_aware() -> None:
    report = AnalysisReport(
        query="q",
        summary="s",
        key_entities=[],
        timeline_events=[],
        citations=[],
    )
    assert report.generated_at.tzinfo is not None
