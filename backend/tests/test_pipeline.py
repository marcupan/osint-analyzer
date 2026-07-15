from app.graph.knowledge_graph import KnowledgeGraph
from app.models.document import Document, SourceType
from app.pipeline import process_document
from app.search.vector_store import SearchHit


class RecordingStore:
    """VectorStore Protocol impl that records what was added — no model, no DB."""

    def __init__(self) -> None:
        self.ids: list[str] = []
        self.documents: list[str] = []

    def add(self, ids: list[str], documents: list[str], metadatas: list[dict[str, str]]) -> None:
        self.ids.extend(ids)
        self.documents.extend(documents)

    def query(self, text: str, top_k: int = 5) -> list[SearchHit]:
        return []


def test_process_document_populates_graph_and_store() -> None:
    graph = KnowledgeGraph()
    store = RecordingStore()
    doc = Document(
        source_type=SourceType.TEXT,
        source_uri="inline",
        title="brief",
        raw_content="NATO deployed forces in Poland. Ukraine resisted.",
    )

    result = process_document(doc, graph, store)

    assert result.chunk_count >= 1
    assert result.entity_count >= 1
    assert graph.to_json()["nodes"]  # entities landed as graph nodes
    assert store.ids  # chunks were embedded
    assert store.ids[0].startswith(str(doc.id))  # stable per-document chunk id
