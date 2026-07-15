# ADR 0002 — LangGraph for the analysis agent

**Status:** Accepted

## Context

Report generation is a multistep flow: retrieve relevant chunks, then synthesize a
report. It must be observable (an analyst wants to see what the agent did) and
extensible toward branching (e.g. re-retrieve when sources are thin).

## Decision

Model the flow as a LangGraph `StateGraph` (`retrieve → generate`) with an accumulating
`decision_log` reducer (`Annotated[list[str], operator.add]`). Nodes are closures bound
to an injected store and LLM; the graph is compiled per request (no module-level
singleton).

## Consequences

- The decision log is surfaced on the report → visible observability ("analyst workflow
  acceleration", not "chat with documents").
- Conditional edges / loops are a natural next step (agentic branching).
- Trade-off: for the current linear two-step, LangGraph is heavier than a plain
  function; justified by the observability and the extensibility runway.
