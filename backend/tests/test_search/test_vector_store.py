from pathlib import Path

from app.search.vector_store import ChromaVectorStore


def test_add_and_query_returns_relevant_hit(tmp_path: Path) -> None:
    store = ChromaVectorStore(persist_dir=str(tmp_path))
    store.add(
        ids=["c1", "c2"],
        documents=["NATO deployed forces in Poland", "Sunny weather in Kyiv"],
        metadatas=[{"document_id": "d1"}, {"document_id": "d2"}],
    )
    hits = store.query("military deployment near Poland", top_k=1)
    assert len(hits) == 1
    assert "Poland" in hits[0].document
    assert hits[0].metadata["document_id"] == "d1"
