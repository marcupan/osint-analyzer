"""Retrieval eval (hit@k, MRR, recall@k) over the fixture OSINT corpus — no API key.

Usage
-----
    cd backend
    uv run python scripts/eval_retrieval.py

Ingests the fixture corpus through the real pipeline into a throwaway ChromaDB
directory, scores every labelled question in `app.evaluation.cases.EVAL_CASES`, prints
the markdown table and replaces the retrieval block in `docs/evaluation.md` (between
the `retrieval-eval` markers) — the rest of that file is left untouched.
"""

import tempfile
from pathlib import Path

from app.evaluation.cases import EVAL_CASES, load_corpus
from app.evaluation.docs_block import replace_block
from app.evaluation.retrieval import evaluate_retrieval, render_markdown
from app.graph.knowledge_graph import KnowledgeGraph
from app.pipeline import process_document
from app.search.vector_store import ChromaVectorStore

DOCS_PATH = Path(__file__).resolve().parents[2] / "docs" / "evaluation.md"
BLOCK_NAME = "retrieval-eval"


def main() -> None:
    docs = load_corpus()

    with tempfile.TemporaryDirectory(prefix="osint-retrieval-eval-") as tmp_dir:
        store = ChromaVectorStore(persist_dir=tmp_dir)
        graph = KnowledgeGraph()
        for doc in docs:
            process_document(doc, graph, store)

        report = evaluate_retrieval(EVAL_CASES, store, corpus_size=len(docs))

    markdown = render_markdown(report)
    print(markdown)

    current = DOCS_PATH.read_text(encoding="utf-8")
    DOCS_PATH.write_text(replace_block(current, BLOCK_NAME, markdown), encoding="utf-8")
    print(f"\nRetrieval block updated in {DOCS_PATH}")


if __name__ == "__main__":
    main()
