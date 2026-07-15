from app.analysis.agent import run_analysis
from app.analysis.llm import StubReportLLM
from app.search.vector_store import SearchHit


class FakeStore:
    def add(self, ids: list[str], documents: list[str], metadatas: list[dict[str, str]]) -> None:
        pass

    def query(self, text: str, top_k: int = 5) -> list[SearchHit]:
        return [
            SearchHit(
                id="c1",
                document="NATO deployed forces in Poland.",
                metadata={"document_id": "d1", "source_uri": "https://ex.com"},
                distance=0.2,
            )
        ]


def test_run_analysis_produces_report_with_decision_log() -> None:
    report = run_analysis("military", 5, FakeStore(), StubReportLLM())

    assert report.summary
    assert len(report.citations) == 1
    # The decision log accumulated one entry per node (retrieve, generate).
    assert len(report.decision_log) == 2
    assert "retrieved" in report.decision_log[0]
    assert "generated" in report.decision_log[1]
