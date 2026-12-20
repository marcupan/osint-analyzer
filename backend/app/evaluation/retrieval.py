"""Deterministic retrieval metrics — no LLM judge, cheap enough to run in CI.

Answers one question: for a labelled query, does the vector store put a document
that actually contains the answer near the top? Ranking is over retrieved chunks;
a chunk counts as relevant when its `source_uri` is one of the case's labelled sources.
"""

from collections.abc import Sequence

from pydantic import BaseModel

from app.evaluation.cases import EvalCase
from app.search.vector_store import SearchHit, VectorStore

DEFAULT_K_VALUES = (1, 3, 5)


class CaseResult(BaseModel):
    """Retrieval outcome for one question."""

    question: str
    relevant_sources: list[str]
    retrieved_sources: list[str]  # in rank order, one entry per retrieved chunk
    first_relevant_rank: int | None  # 1-based; None = no relevant chunk retrieved

    def hit_at(self, k: int) -> bool:
        return self.first_relevant_rank is not None and self.first_relevant_rank <= k

    def reciprocal_rank(self) -> float:
        return 0.0 if self.first_relevant_rank is None else 1.0 / self.first_relevant_rank

    def recall_at(self, k: int) -> float:
        """Share of labelled sources that appear anywhere in the top-k chunks."""

        found = set(self.retrieved_sources[:k]) & set(self.relevant_sources)
        return len(found) / len(self.relevant_sources)


class RetrievalReport(BaseModel):
    """Aggregate metrics over the whole eval set."""

    k_values: list[int]
    corpus_size: int
    cases: list[CaseResult]

    def hit_rate(self, k: int) -> float:
        return sum(c.hit_at(k) for c in self.cases) / len(self.cases)

    def mrr(self) -> float:
        return sum(c.reciprocal_rank() for c in self.cases) / len(self.cases)

    def mean_recall(self, k: int) -> float:
        return sum(c.recall_at(k) for c in self.cases) / len(self.cases)


def first_relevant_rank(hits: Sequence[SearchHit], relevant: Sequence[str]) -> int | None:
    """1-based rank of the first hit whose source is labelled relevant."""

    wanted = set(relevant)
    for rank, hit in enumerate(hits, start=1):
        if hit.metadata.get("source_uri") in wanted:
            return rank
    return None


def evaluate_case(case: EvalCase, store: VectorStore, max_k: int) -> CaseResult:
    hits = store.query(case.question, top_k=max_k)

    return CaseResult(
        question=case.question,
        relevant_sources=case.relevant_sources,
        retrieved_sources=[hit.metadata.get("source_uri", "") for hit in hits],
        first_relevant_rank=first_relevant_rank(hits, case.relevant_sources),
    )


def evaluate_retrieval(
    cases: Sequence[EvalCase],
    store: VectorStore,
    corpus_size: int,
    k_values: Sequence[int] = DEFAULT_K_VALUES,
) -> RetrievalReport:
    """Query the store once per case at the largest k; smaller k are prefixes of it."""

    if not cases:
        raise ValueError("retrieval eval needs at least one case")

    max_k = max(k_values)
    return RetrievalReport(
        k_values=sorted(k_values),
        corpus_size=corpus_size,
        cases=[evaluate_case(case, store, max_k) for case in cases],
    )


def render_markdown(report: RetrievalReport) -> str:
    """Aggregate + per-question table, ready to paste into docs/evaluation.md."""

    ks = report.k_values
    max_k = max(ks)
    lines = [
        f"Eval set: {len(report.cases)} questions over a {report.corpus_size}-document "
        "fixture corpus; embeddings `all-MiniLM-L6-v2` (local, no API key).",
        "",
        "| Metric | Value |",
        "|---|---|",
    ]
    lines += [f"| hit@{k} | {report.hit_rate(k):.3f} |" for k in ks]
    lines += [
        f"| MRR@{max_k} | {report.mrr():.3f} |",
        f"| recall@{max_k} (all labelled sources) | {report.mean_recall(max_k):.3f} |",
        "",
        "| # | Question | First relevant rank | " + f"recall@{max_k} |",
        "|---|---|---|---|",
    ]
    for i, case in enumerate(report.cases, start=1):
        q = case.question if len(case.question) <= 80 else case.question[:77] + "..."
        rank = "—" if case.first_relevant_rank is None else str(case.first_relevant_rank)
        lines.append(f"| {i} | {q} | {rank} | {case.recall_at(max_k):.2f} |")

    return "\n".join(lines)
