import pytest

from app.search.semantic_search import search
from app.search.vector_store import SearchHit


class FakeVectorStore:
    """Implements the VectorStore Protocol without a model or a database."""

    def add(self, ids: list[str], documents: list[str], metadatas: list[dict[str, str]]) -> None:
        pass

    def query(self, text: str, top_k: int = 5) -> list[SearchHit]:
        return [
            SearchHit(
                id="c1",
                document="NATO deployed forces in Poland",
                metadata={"document_id": "d1", "source_uri": "https://ex.com/a"},
                distance=0.25,
            )
        ]


def test_search_maps_hit_to_result_and_scores() -> None:
    results = search("military", 5, FakeVectorStore())
    assert len(results) == 1
    assert results[0].document_id == "d1"
    assert results[0].source_uri == "https://ex.com/a"
    assert results[0].score == pytest.approx(1.0 / 1.25)  # 1 / (1 + distance)
