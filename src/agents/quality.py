"""QualityAgent: parallel quality checks (ambiguity, conflict, completeness) + merge.

Subgraph flow:
  START ─┬→ ambiguity_check  ─┐
         ├→ conflict_check    ─┼→ quality_merge → END
         └→ completeness_check┘
"""

import logging

from langgraph.graph import StateGraph, START, END

from src.state import RequirementsState
from src.nodes.ambiguity_check import ambiguity_check
from src.nodes.conflict_check import conflict_check
from src.nodes.completeness_check import completeness_check
from src.nodes.quality_merge import quality_merge
from src.nodes.question_generate import question_generate

logger = logging.getLogger(__name__)


def build_quality_graph() -> StateGraph:
    """Build the quality analysis subgraph with parallel fan-out/fan-in."""
    graph = StateGraph(RequirementsState)

    graph.add_node("ambiguity_check", ambiguity_check)
    graph.add_node("conflict_check", conflict_check)
    graph.add_node("completeness_check", completeness_check)
    graph.add_node("quality_merge", quality_merge)
    graph.add_node("question_generate", question_generate)

    # Fan-out: START dispatches to all 3 checks in parallel
    graph.add_edge(START, "ambiguity_check")
    graph.add_edge(START, "conflict_check")
    graph.add_edge(START, "completeness_check")

    # Fan-in: all checks feed into quality_merge
    graph.add_edge("ambiguity_check", "quality_merge")
    graph.add_edge("conflict_check", "quality_merge")
    graph.add_edge("completeness_check", "quality_merge")

    # Generate supplementary questions after quality merge
    graph.add_edge("quality_merge", "question_generate")
    graph.add_edge("question_generate", END)

    logger.info("QualityAgent subgraph built")
    return graph
