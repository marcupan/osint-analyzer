from pathlib import Path

import pytest

from app.evaluation.cases import EVAL_CASES, EvalCase, load_corpus
from app.evaluation.retrieval import (
    CaseResult,
    RetrievalReport,
    evaluate_retrieval,
    first_relevant_rank,
    render_markdown,
)
from app.graph.knowledge_graph import KnowledgeGraph
from app.pipeline import process_document
from app.search.vector_store import ChromaVectorStore, SearchHit


def _hit(source: str) -> SearchHit:
    return SearchHit(id=source, document="", metadata={"source_uri": source}, distance=0.0)


class _FakeStore:
    """Returns a fixed ranking regardless of the query."""

    def __init__(self, sources: list[str]) -> None:
        self._hits = [_hit(s) for s in sources]

    def add(self, ids: list[str], documents: list[str], metadatas: list[dict[str, str]]) -> None:
        return None

    def query(self, text: str, top_k: int = 5) -> list[SearchHit]:
        return self._hits[:top_k]


def test_first_relevant_rank_is_one_based() -> None:
    hits = [_hit("a"), _hit("b"), _hit("c")]
    assert first_relevant_rank(hits, ["b"]) == 2
    assert first_relevant_rank(hits, ["z"]) is None


def test_case_metrics() -> None:
    case = CaseResult(
        question="q",
        relevant_sources=["b", "d"],
        retrieved_sources=["a", "b", "c", "d"],
        first_relevant_rank=2,
    )
    assert not case.hit_at(1)
    assert case.hit_at(3)
    assert case.reciprocal_rank() == 0.5
    assert case.recall_at(3) == 0.5  # only "b" in top-3
    assert case.recall_at(4) == 1.0


def test_report_aggregates_over_cases() -> None:
    cases = [
        EvalCase(question="q1", ground_truth="", relevant_sources=["a"]),
        EvalCase(question="q2", ground_truth="", relevant_sources=["c"]),
        EvalCase(question="q3", ground_truth="", relevant_sources=["missing"]),
    ]
    report = evaluate_retrieval(cases, _FakeStore(["a", "b", "c"]), corpus_size=3, k_values=[1, 3])

    assert report.hit_rate(1) == pytest.approx(1 / 3)
    assert report.hit_rate(3) == pytest.approx(2 / 3)
    assert report.mrr() == pytest.approx((1 + 1 / 3 + 0) / 3)
    assert "| hit@1 | 0.333 |" in render_markdown(report)


def test_empty_eval_set_is_rejected() -> None:
    with pytest.raises(ValueError):
        evaluate_retrieval([], _FakeStore([]), corpus_size=0)


def test_every_labelled_source_exists_in_corpus() -> None:
    uris = {doc.source_uri for doc in load_corpus()}
    for case in EVAL_CASES:
        assert set(case.relevant_sources) <= uris, case.question


@pytest.fixture(scope="module")
def fixture_report(tmp_path_factory: pytest.TempPathFactory) -> RetrievalReport:
    store = ChromaVectorStore(persist_dir=str(Path(tmp_path_factory.mktemp("chroma"))))
    graph = KnowledgeGraph()
    docs = load_corpus()
    for doc in docs:
        process_document(doc, graph, store)
    return evaluate_retrieval(EVAL_CASES, store, corpus_size=len(docs))


def test_retrieval_quality_does_not_regress(fixture_report: RetrievalReport) -> None:
    # Measured: 1.000 on every metric (docs/evaluation.md). Floors allow one question to
    # slip to rank 2 (cross-platform float differences in embeddings); anything worse is a
    # real regression in chunking, embeddings or the store.
    assert fixture_report.hit_rate(1) >= 0.875
    assert fixture_report.mrr() >= 0.9
