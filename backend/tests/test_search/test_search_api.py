from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_vector_store
from app.main import app
from app.search.vector_store import SearchHit


class FakeVectorStore:
    def add(self, ids: list[str], documents: list[str], metadatas: list[dict[str, str]]) -> None:
        pass

    def query(self, text: str, top_k: int = 5) -> list[SearchHit]:
        return [
            SearchHit(
                id="c1",
                document="NATO deployed forces in Poland",
                metadata={"document_id": "d1", "source_uri": "https://ex.com"},
                distance=0.2,
            )
        ]


@pytest.fixture
def search_client() -> Iterator[TestClient]:
    app.dependency_overrides[get_vector_store] = lambda: FakeVectorStore()
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_search_endpoint_returns_results(search_client: TestClient) -> None:
    resp = search_client.post("/api/v1/search/", json={"query": "military", "top_k": 3})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["document_id"] == "d1"
    assert data[0]["score"] > 0
