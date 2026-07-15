from app.analysis.llm import StubReportLLM
from app.analysis.report_generator import generate_report
from app.search.vector_store import SearchHit


def test_generate_report_attaches_grounded_citations() -> None:
    hits = [
        SearchHit(
            id="c1",
            document="NATO deployed forces in Poland.",
            metadata={"document_id": "d1", "source_uri": "https://ex.com/a"},
            distance=0.1,
        )
    ]
    report = generate_report("military Poland", hits, StubReportLLM())

    assert report.query == "military Poland"
    assert report.summary  # the stub produced a body
    assert len(report.citations) == 1
    assert report.citations[0].document_id == "d1"
    assert report.citations[0].source_uri == "https://ex.com/a"


def test_generate_report_with_no_hits_has_no_citations() -> None:
    report = generate_report("empty", [], StubReportLLM())
    assert report.citations == []
