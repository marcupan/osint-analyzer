"""Contract tests for the shared Pydantic models."""

import pytest
from pydantic import ValidationError

from app.models.document import Document, SourceType
from app.models.report import AnalysisReport, ReportRequest
from app.models.search import SearchRequest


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


@pytest.mark.parametrize("bad", [0, -1, 51, 1000])
def test_search_request_rejects_out_of_range_top_k(bad: int) -> None:
    with pytest.raises(ValidationError):
        SearchRequest(query="x", top_k=bad)


@pytest.mark.parametrize("bad", [0, -1, 51, 1000])
def test_report_request_rejects_out_of_range_max_sources(bad: int) -> None:
    with pytest.raises(ValidationError):
        ReportRequest(query="x", max_sources=bad)


def test_requests_accept_in_range_values() -> None:
    assert SearchRequest(query="x", top_k=10).top_k == 10
    assert ReportRequest(query="x", max_sources=10).max_sources == 10
