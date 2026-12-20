# Evaluation

Two layers: a deterministic **retrieval eval** (no LLM, runs in CI on every push) and
an LLM-judged **RAGAS eval** of the generated reports (needs an API key, run by hand).

## Retrieval eval (no LLM judge)

Question: for each labelled question, does the vector store rank a chunk from a
document that actually contains the answer near the top? Each question in
`backend/app/evaluation/cases.py` is labelled with the fixture document(s) that
support it (question 8 is multi-hop and needs three).

<!-- retrieval-eval:start -->
Eval set: 8 questions over a 6-document fixture corpus; embeddings `all-MiniLM-L6-v2` (local, no API key).

| Metric | Value |
|---|---|
| hit@1 | 1.000 |
| hit@3 | 1.000 |
| hit@5 | 1.000 |
| MRR@5 | 1.000 |
| recall@5 (all labelled sources) | 1.000 |

| # | Question | First relevant rank | recall@5 |
|---|---|---|---|
| 1 | What system did Arcbridge Defense Systems agree to supply to Task Force Halcy... | 1 | 1.00 |
| 2 | When is the first batch of Kestrel-VI units due for delivery, and how many un... | 1 | 1.00 |
| 3 | What unusual behavior did the MV Solen Pathfinder show near the Port of Veyra... | 1 | 1.00 |
| 4 | Who is Solen Robotics' new Chief Technology Officer, and where did she previo... | 1 | 1.00 |
| 5 | What happened during the intrusion attempt at Draymoor Naval Base, and which ... | 1 | 1.00 |
| 6 | What changes does satellite imagery show at the Northbay Logistics Hub betwee... | 1 | 1.00 |
| 7 | What new product did Arcbridge Defense Systems unveil at the Veyra Defense Ex... | 1 | 1.00 |
| 8 | Which organizations are connected to the Kestrel-VI program across these repo... | 1 | 1.00 |
<!-- retrieval-eval:end -->

- **hit@k** — share of questions with at least one relevant chunk in the top k.
- **MRR** — mean of 1 / rank of the first relevant chunk (0 if none in the top k).
- **recall@k** — share of a question's labelled documents found in the top k.

**Read these numbers as a regression guard, not as a quality claim.** Every fixture
document fits in one chunk, so the store holds 6 chunks and top-5 returns almost the
whole corpus; each question also names its document's distinctive entities. Perfect
scores here are a ceiling effect: the set is too easy to tell good retrieval from
mediocre. A larger corpus with near-duplicate distractor documents is the next step
before these numbers say anything about real-world retrieval.

Regenerate: `cd backend && uv run python scripts/eval_retrieval.py`. The same eval runs
in `pytest` (`tests/test_evaluation/test_retrieval.py`) with floors at these values,
so a retrieval regression fails CI.

## RAGAS eval (LLM judge)

<!-- ragas-eval:start -->
**Status: TBD — not yet run.** No `OPENAI_API_KEY` has been used to execute
`backend/scripts/eval_ragas.py` yet. The tables below are placeholders, not
measurements — do not cite them as evidence of quality.

### Aggregate scores

| Metric | Mean score |
|---|---|
| faithfulness | TBD |
| answer_relevancy | TBD |
| context_precision | TBD |
| context_recall | TBD |

### Per-question scores

TBD — populated by re-running the script.
<!-- ragas-eval:end -->

### Methodology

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

### How to run it for real

```bash
cd backend
uv sync --extra dev          # installs ragas (dev-only, not a runtime dependency)
export OPENAI_API_KEY=sk-... # or set it in backend/.env
uv run python scripts/eval_ragas.py
```

The script replaces only the results block above (between the `ragas-eval` markers)
and prints the same markdown to stdout; the retrieval section and this prose are left
untouched. It exits with a clear message (not fabricated scores) if `OPENAI_API_KEY`
is unset or `ragas`/`datasets` aren't installed.

### Known caveats to interpret results honestly, once they exist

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
