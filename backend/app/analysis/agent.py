"""LangGraph agent for OSINT analysis: retrieve → generate, with a decision log.

The graph is built per request with an injected store and LLM (no module-level
singleton), and each node appends to `decision_log` via an accumulating reducer.
"""

import operator
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, StateGraph

from app.analysis.llm import ReportLLM
from app.analysis.report_generator import generate_report
from app.models.report import AnalysisReport
from app.search.vector_store import SearchHit, VectorStore


class AgentState(TypedDict):
    query: str
    top_k: int
    hits: list[SearchHit]
    report: AnalysisReport | None
    decision_log: Annotated[list[str], operator.add]  # reducer: nodes append, not overwrite


def build_agent(store: VectorStore, llm: ReportLLM) -> Any:
    """Compile a retrieve→generate graph bound (via closures) to a store and an LLM.

    Returns the compiled graph typed as Any — langgraph's CompiledStateGraph generics
    are volatile; the state contract is enforced at `run_analysis`.
    """

    def retrieve(state: AgentState) -> dict[str, Any]:
        hits = store.query(state["query"], state["top_k"])

        return {"hits": hits, "decision_log": [f"retrieved {len(hits)} chunks"]}

    def generate(state: AgentState) -> dict[str, Any]:
        report = generate_report(state["query"], state["hits"], llm)

        return {
            "report": report,
            "decision_log": [f"generated report with {len(report.citations)} citations"],
        }

    workflow = StateGraph(AgentState)
    workflow.add_node("retrieve", retrieve)
    workflow.add_node("generate", generate)
    workflow.set_entry_point("retrieve")
    workflow.add_edge("retrieve", "generate")
    workflow.add_edge("generate", END)

    return workflow.compile()


def run_analysis(query: str, top_k: int, store: VectorStore, llm: ReportLLM) -> AnalysisReport:
    """Execute the agent and return the report with its decision log attached."""
    agent = build_agent(store, llm)
    initial: AgentState = {
        "query": query,
        "top_k": top_k,
        "hits": [],
        "report": None,
        "decision_log": [],
    }
    final = agent.invoke(initial)
    report: AnalysisReport | None = final["report"]
    if report is None:
        raise RuntimeError("agent produced no report")
    report.decision_log = final["decision_log"]
    return report
