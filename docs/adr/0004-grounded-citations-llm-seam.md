# ADR 0004 — Grounded citations + an LLM seam

**Status:** Accepted

## Context

LLM-written reports must be trustworthy: an analyst has to trace every claim to a real
source, and the system must run offline (demos, tests) as well as with a real model.

## Decision

The LLM produces only the prose (`ReportBody`: summary, key entities, timeline).
Citations are built by the application from the actual retrieved chunks — never by the
LLM. The LLM sits behind a `ReportLLM` Protocol with `StubReportLLM` (offline/tests) and
`OpenAIReportLLM` (structured output); `default_report_llm()` selects by key presence.

## Consequences

- Even if the model's prose drifts, citations point to real, retrievable documents.
- Offline demo and deterministic tests via the stub; real analysis with a key.
- Trade-off: the OpenAI path is not unit-tested (needs a key/mock); the stub is a
  placeholder — the value comes with a real model.
