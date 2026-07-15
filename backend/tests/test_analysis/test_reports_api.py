from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.analysis.llm import StubReportLLM
from app.api.deps import get_report_llm, get_vector_store
from app.main import app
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


@pytest.fixture
def reports_client() -> Iterator[TestClient]:
    app.dependency_overrides[get_vector_store] = lambda: FakeStore()
    app.dependency_overrides[get_report_llm] = lambda: StubReportLLM()
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_reports_endpoint_returns_cited_report(reports_client: TestClient) -> None:
    resp = reports_client.post(
        "/api/v1/reports/", json={"query": "military Poland", "max_sources": 3}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["query"] == "military Poland"
    assert len(data["citations"]) == 1
    assert data["citations"][0]["source_uri"] == "https://ex.com"
    assert len(data["decision_log"]) == 2
