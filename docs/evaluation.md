# RAGAS Evaluation Results

**Status: TBD — not yet run.** No `OPENAI_API_KEY` has been used to execute
`backend/scripts/eval_ragas.py` in this environment. Every number below is a
placeholder, not a measurement — do not cite this page as evidence of quality until
it has been regenerated for real.

## Methodology (implemented, ready to run)

1. `backend/scripts/eval_ragas.py` loads a fixture OSINT corpus — six short, entirely
   fictional intelligence-style reports — from
   `backend/scripts/fixtures/osint_eval_corpus.json`.
2. The corpus is ingested through the real pipeline
   (`app.pipeline.process_document`) into a throwaway ChromaDB directory (deleted
   after the run — the app's persistent `.chroma/` store is never touched).
3. For each of 8 fixed (question, ground_truth) pairs, the script calls the real
   `VectorStore.query` for retrieval and the real
   `app.analysis.report_generator.generate_report` for generation, backed by the real
   `OpenAIReportLLM` (`gpt-4o-mini`) — never the offline stub, since a stub's
   deterministic canned text would make faithfulness/relevancy scores meaningless.
4. Rows are assembled into ragas' v1 dataset schema — `question`, `contexts`,
   `answer`, `ground_truth` — one row per question.
5. `ragas.evaluate()` scores the batch with four metrics, each requiring an LLM judge
   (`gpt-4o-mini`) and, for `answer_relevancy`, an embeddings model:

   | Metric | What it measures |
   |---|---|
   | `faithfulness` | Are the claims in the generated report's summary actually supported by the retrieved chunks (no hallucination)? |
   | `answer_relevancy` | Does the summary actually address the question asked (vs. a generic or evasive answer)? |
   | `context_precision` | Are the retrieved chunks ranked so the relevant ones come first? |
   | `context_recall` | Did retrieval surface everything needed to support the `ground_truth` answer? |

## Aggregate scores

| Metric | Mean score |
|---|---|
| faithfulness | TBD |
| answer_relevancy | TBD |
| context_precision | TBD |
| context_recall | TBD |

## Per-question scores

TBD — populated by re-running the script; see the table shape it produces in
`backend/scripts/eval_ragas.py::render_markdown`.

## How to run it for real

```bash
cd backend
uv sync --extra dev          # installs ragas (dev-only, not a runtime dependency)
export OPENAI_API_KEY=sk-... # or set it in backend/.env
uv run python scripts/eval_ragas.py
```

The script overwrites this file with real numbers and also prints the same markdown
table to stdout. It exits with a clear message (not fabricated scores) if
`OPENAI_API_KEY` is unset or `ragas`/`datasets` aren't installed.

## Known caveats to interpret results honestly, once they exist

- **8 questions is a smoke-test-sized eval set, not a statistically powered one.**
  Treat the numbers as "does the pipeline roughly work end to end", not as a
  publishable benchmark.
- The corpus is fictional and was written to be retrieval-friendly (each document
  maps cleanly to one or two questions). Real OSINT text is messier; scores here are
  an upper bound on real-world performance, not a prediction of it.
- `context_precision`/`context_recall`/`answer_relevancy` all depend on the same
  judge model (`gpt-4o-mini`) that also, in production, could be asked to generate
  the report itself — using a stronger or different judge model would likely move
  the numbers. This is a known limitation of single-model LLM-as-judge setups, not
  specific to this project.
- `top_k` is fixed at 5 in the harness; it is not swept, so these results say nothing
  about how retrieval depth trades off precision vs. recall.
