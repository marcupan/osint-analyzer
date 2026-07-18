"""Standalone RAGAS evaluation harness for the OSINT Analyzer RAG pipeline.

This is a one-shot script, not a pytest test — it exercises the REAL pipeline end to
end (ingestion, embedding, retrieval, LLM report generation) against a fixture OSINT
corpus, then scores the results with ragas' four standard RAG metrics.

Usage
-----
    export OPENAI_API_KEY=sk-...       # or set it in backend/.env
    cd backend
    uv sync --extra dev                # installs ragas + friends (not a base dependency)
    uv run python scripts/eval_ragas.py

What it does
------------
1. Loads a fixture OSINT corpus (`scripts/fixtures/osint_eval_corpus.json`) — six
   short fictional intelligence-style reports, deliberately invented (no real people,
   companies, or events) so the eval is self-contained and copyright-free.
2. Ingests that corpus through the real pipeline (`app.pipeline.process_document`)
   into a throwaway ChromaDB directory that is deleted when the script exits — this
   never touches the app's persistent `.chroma/` store.
3. For each (question, ground_truth) pair in `EVAL_CASES`, retrieves context with the
   real `VectorStore.query` and generates a report with the real
   `app.analysis.report_generator.generate_report`, backed by the real
   `OpenAIReportLLM` (never the offline stub — a stub's canned "Stub analysis for..."
   text would make faithfulness/relevancy scores meaningless).
4. Assembles a ragas v1-schema dataset: `question` / `contexts` / `answer` /
   `ground_truth`.
5. Runs `faithfulness`, `answer_relevancy`, `context_precision`, `context_recall`.
6. Prints a markdown results table and writes it to `docs/evaluation.md`.

Why the "deprecated" ragas API
-------------------------------
As of ragas 0.4.x, the batch `ragas.evaluate(dataset, metrics=[...])` entry point and
the classic `question/contexts/answer/ground_truth` column names are deprecated in
favor of `ragas.metrics.collections` + the `@experiment` decorator (per-sample async
scoring). This script still uses the classic API on purpose: it is the most direct way
to compute these four named aggregate metrics over a fixed labeled batch, ragas 0.4.3
still ships and documents it (verified against the pinned version's source before
writing this script), and pinning `ragas<0.5` in pyproject.toml protects against the
next major release actually removing it. Revisit this if/when the project upgrades
past ragas 0.5.

Credentials
-----------
Every one of the four requested metrics needs an LLM judge (faithfulness and the
context metrics call an LLM to check entailment/relevance; answer_relevancy also needs
an embeddings model). There is no meaningful "no-LLM" subset of *these four* metrics —
ragas' non-LLM variants (`NonLLMContextPrecisionWithReference`, `NonLLMContextRecall`)
score retrieved text against a `reference_contexts` field this dataset does not have,
and shoehorning `ground_truth` into that role would produce a number without the
meaning the metric name implies. So: no `OPENAI_API_KEY` -> this script explains what
to set and exits(1). It never fabricates or substitutes scores.
"""

import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, SecretStr

from app.analysis.llm import ReportLLM, default_report_llm
from app.analysis.report_generator import generate_report
from app.core.config import settings
from app.graph.knowledge_graph import KnowledgeGraph
from app.models.document import Document, SourceType
from app.pipeline import process_document
from app.search.vector_store import ChromaVectorStore, VectorStore

TOP_K = 5
JUDGE_MODEL = "gpt-4o-mini"  # same model OpenAIReportLLM uses, kept in sync deliberately
METRIC_NAMES = ["faithfulness", "answer_relevancy", "context_precision", "context_recall"]

_SCRIPT_DIR = Path(__file__).resolve().parent
FIXTURE_PATH = _SCRIPT_DIR / "fixtures" / "osint_eval_corpus.json"
DOCS_OUTPUT_PATH = _SCRIPT_DIR.parents[1] / "docs" / "evaluation.md"

_NO_KEY_MESSAGE = """
No OPENAI_API_KEY set — cannot run the RAGAS evaluation.

Every metric this script runs (faithfulness, answer_relevancy, context_precision,
context_recall) needs an LLM judge, and generating the reports under test needs the
real OpenAIReportLLM (the offline stub would make the scores meaningless). There is no
partial "no-LLM" run to fall back to for these four metrics.

To run it for real:
    export OPENAI_API_KEY=sk-...
  or set OPENAI_API_KEY=sk-... in backend/.env

Then re-run:
    uv run python scripts/eval_ragas.py
""".strip()

_MISSING_RAGAS_MESSAGE = """
OPENAI_API_KEY is set, but the `ragas` package (and/or `datasets`) is not installed.

Install the dev extra, which includes ragas:
    uv sync --extra dev

Import error was: {error}
""".strip()


class EvalCase(BaseModel):
    """One (question, ground_truth) pair for the eval dataset."""

    question: str
    ground_truth: str


class RagasRow(BaseModel):
    """One assembled row in the ragas v1 dataset schema."""

    question: str
    contexts: list[str]
    answer: str
    ground_truth: str


# Grounded in scripts/fixtures/osint_eval_corpus.json — six fictional OSINT reports
# covering a procurement contract, a maritime AIS anomaly, a personnel move, a cyber
# intrusion, satellite imagery, and a product launch, all threaded through the same
# fictional "Kestrel-VI" program so retrieval has real cross-document signal to find.
EVAL_CASES: list[EvalCase] = [
    EvalCase(
        question=(
            "What system did Arcbridge Defense Systems agree to supply to Task Force "
            "Halcyon, and what was the contract worth?"
        ),
        ground_truth=(
            "Arcbridge Defense Systems agreed to supply the Kestrel-VI loitering "
            "munition system to Task Force Halcyon under a $42 million contract "
            "announced on 14 March 2026."
        ),
    ),
    EvalCase(
        question=(
            "When is the first batch of Kestrel-VI units due for delivery, and how "
            "many units does it include?"
        ),
        ground_truth=(
            "The first batch of 300 Kestrel-VI units is scheduled for delivery in September 2026."
        ),
    ),
    EvalCase(
        question=(
            "What unusual behavior did the MV Solen Pathfinder show near the Port of "
            "Veyra, and what do analysts believe it indicates?"
        ),
        ground_truth=(
            "On 2 April 2026 the MV Solen Pathfinder disabled its AIS transponder for "
            "eleven hours about 40 nautical miles off the Port of Veyra; analysts "
            "assess with low-to-medium confidence this is consistent with transferring "
            "components for the Kestrel-VI program."
        ),
    ),
    EvalCase(
        question=(
            "Who is Solen Robotics' new Chief Technology Officer, and where did she "
            "previously work?"
        ),
        ground_truth=(
            "Elena Voss became Solen Robotics' Chief Technology Officer effective "
            "1 May 2026; she previously led the autonomous-systems division at "
            "Arcbridge Defense Systems for six years."
        ),
    ),
    EvalCase(
        question=(
            "What happened during the intrusion attempt at Draymoor Naval Base, and "
            "which systems were targeted?"
        ),
        ground_truth=(
            "On 19 April 2026, Draymoor Naval Base's security team detected and "
            "contained an intrusion attempt attributed with medium confidence to the "
            "group GreyTide; it targeted logistics scheduling systems, not classified "
            "networks, and no operational data was confirmed exfiltrated."
        ),
    ),
    EvalCase(
        question=(
            "What changes does satellite imagery show at the Northbay Logistics Hub "
            "between March and April 2026?"
        ),
        ground_truth=(
            "Between the 3 March and 27 April 2026 satellite passes, two new "
            "hangar-sized structures were completed at the Northbay Logistics Hub and "
            "vehicle density in the eastern storage yard roughly doubled, consistent "
            "with expanding storage capacity for the Kestrel-VI program."
        ),
    ),
    EvalCase(
        question=(
            "What new product did Arcbridge Defense Systems unveil at the Veyra "
            "Defense Expo, and who is the launch customer?"
        ),
        ground_truth=(
            "Arcbridge Defense Systems unveiled the Aegis Bramble counter-drone "
            "system at the Veyra Defense Expo on 9 May 2026, with Task Force Halcyon "
            "listed as the launch customer."
        ),
    ),
    EvalCase(
        question=(
            "Which organizations are connected to the Kestrel-VI program across these reports?"
        ),
        ground_truth=(
            "Arcbridge Defense Systems (manufacturer), Task Force Halcyon "
            "(customer/operator), Kestrel Maritime Group (vessel operator possibly "
            "transporting components), and the Northbay Logistics Hub (expanding "
            "storage capacity) are all connected to the Kestrel-VI program."
        ),
    ),
]


def _require_openai_key() -> str:
    """Return the configured OpenAI key, or exit with guidance if none is set."""

    if not settings.openai_api_key:
        print(_NO_KEY_MESSAGE)
        raise SystemExit(1)

    return settings.openai_api_key


def load_corpus(path: Path) -> list[Document]:
    """Load the fixture OSINT corpus and wrap each entry as a `Document`."""

    raw: list[dict[str, str]] = json.loads(path.read_text(encoding="utf-8"))

    return [
        Document(
            source_type=SourceType.TEXT,
            source_uri=item["source_uri"],
            title=item["title"],
            raw_content=item["content"],
        )
        for item in raw
    ]


def ingest_corpus(docs: list[Document], graph: KnowledgeGraph, store: VectorStore) -> None:
    """Run every fixture document through the real ingestion pipeline."""

    for doc in docs:
        result = process_document(doc, graph, store)
        print(
            f"  ingested {result.title!r}: "
            f"{result.chunk_count} chunks, {result.entity_count} entities"
        )


def run_case(case: EvalCase, store: VectorStore, llm: ReportLLM) -> RagasRow:
    """Retrieve context and generate a report for one question, via the real pipeline."""

    hits = store.query(case.question, top_k=TOP_K)
    report = generate_report(case.question, hits, llm)

    return RagasRow(
        question=case.question,
        contexts=[hit.document for hit in hits],
        answer=report.summary,
        ground_truth=case.ground_truth,
    )


def render_markdown(result: Any, rows: list[RagasRow], corpus_size: int) -> str:
    """Render aggregate + per-question ragas scores as a markdown report."""

    df = result.to_pandas()
    generated_at = datetime.now(UTC).isoformat(timespec="seconds")

    lines = [
        "# RAGAS Evaluation Results",
        "",
        f"Generated: {generated_at}",
        "",
        f"- Judge model: `{JUDGE_MODEL}` (OpenAI, via ragas)",
        f"- Report LLM under test: `OpenAIReportLLM` (`{JUDGE_MODEL}`)",
        f"- Eval set: {len(rows)} questions over a {corpus_size}-document fixture OSINT "
        "corpus (`backend/scripts/fixtures/osint_eval_corpus.json`)",
        "- Harness: `backend/scripts/eval_ragas.py`",
        "",
        "## Aggregate scores",
        "",
        "| Metric | Mean score |",
        "|---|---|",
    ]

    for name in METRIC_NAMES:
        mean_score = float(df[name].mean())
        lines.append(f"| {name} | {mean_score:.3f} |")

    lines += [
        "",
        "## Per-question scores",
        "",
        "| # | Question | " + " | ".join(METRIC_NAMES) + " |",
        "|---|---|" + "---|" * len(METRIC_NAMES),
    ]

    for i, row in enumerate(df.itertuples(index=False), start=1):
        question = str(row.question)
        question_short = question if len(question) <= 90 else question[:87] + "..."
        scores = " | ".join(f"{float(getattr(row, name)):.3f}" for name in METRIC_NAMES)
        lines.append(f"| {i} | {question_short} | {scores} |")

    lines += [
        "",
        "## Methodology",
        "",
        "1. The fixture corpus is ingested through the real `app.pipeline.process_document` "
        "into a throwaway ChromaDB directory (deleted after the run).",
        "2. For each question, `VectorStore.query` retrieves the top "
        f"{TOP_K} chunks and `app.analysis.report_generator.generate_report` writes a "
        "cited report using the real `OpenAIReportLLM` — the offline stub is never used "
        "for an evaluation run.",
        "3. Rows are assembled into the ragas v1 schema (`question`, `contexts`, "
        "`answer`, `ground_truth`) and scored with `ragas.evaluate` using "
        "`faithfulness`, `answer_relevancy`, `context_precision`, `context_recall`.",
        "4. Regenerate with `uv run python scripts/eval_ragas.py` "
        "(requires `OPENAI_API_KEY` and `uv sync --extra dev`).",
        "",
    ]

    return "\n".join(lines)


def main() -> None:
    api_key = _require_openai_key()

    try:
        from datasets import Dataset
        from langchain_openai import ChatOpenAI, OpenAIEmbeddings
        from ragas import evaluate
        from ragas.metrics import (
            answer_relevancy,
            context_precision,
            context_recall,
            faithfulness,
        )
    except ImportError as exc:
        print(_MISSING_RAGAS_MESSAGE.format(error=exc))
        raise SystemExit(1) from exc

    print(f"Loading fixture corpus from {FIXTURE_PATH} ...")
    docs = load_corpus(FIXTURE_PATH)

    with tempfile.TemporaryDirectory(prefix="osint-eval-chroma-") as tmp_dir:
        store: VectorStore = ChromaVectorStore(persist_dir=tmp_dir)
        graph = KnowledgeGraph()

        print(f"Ingesting {len(docs)} corpus documents into a throwaway ChromaDB store ...")
        ingest_corpus(docs, graph, store)

        llm: ReportLLM = default_report_llm()
        print(f"Report LLM under test: {type(llm).__name__}")

        print(f"Running retrieval + report generation for {len(EVAL_CASES)} eval questions ...")
        rows = [run_case(case, store, llm) for case in EVAL_CASES]

    dataset = Dataset.from_dict(
        {
            "question": [row.question for row in rows],
            "contexts": [row.contexts for row in rows],
            "answer": [row.answer for row in rows],
            "ground_truth": [row.ground_truth for row in rows],
        }
    )

    judge_llm = ChatOpenAI(model=JUDGE_MODEL, api_key=SecretStr(api_key))
    judge_embeddings = OpenAIEmbeddings(api_key=SecretStr(api_key))

    print(f"Running ragas metrics: {', '.join(METRIC_NAMES)} ...")
    result = evaluate(
        dataset,
        metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
        llm=judge_llm,
        embeddings=judge_embeddings,
    )

    markdown = render_markdown(result, rows, corpus_size=len(docs))
    print()
    print(markdown)

    DOCS_OUTPUT_PATH.write_text(markdown, encoding="utf-8")
    print(f"Results written to {DOCS_OUTPUT_PATH}")


if __name__ == "__main__":
    main()
