"""LangGraph agent for OSINT analysis.

State machine:
  retrieve → extract_entities → build_context → generate_report

Each node receives the accumulated AgentState and returns a partial update.
LangGraph merges updates into state before passing to the next node.
"""

from typing import Any, TypedDict
from uuid import UUID

from langgraph.graph import StateGraph

from app.models.report import AnalysisReport


class AgentState(TypedDict):
    query: str
    document_ids: list[UUID] | None
    retrieved_chunks: list[dict[str, Any]]
    entities: list[str]
    report: AnalysisReport | None


def build_analysis_graph() -> StateGraph[AgentState, None, AgentState, AgentState]:
    """Construct and compile the LangGraph analysis workflow."""
    # TODO: Task 19
    raise NotImplementedError


# Compiled graph — reused across requests
analysis_graph = build_analysis_graph()
