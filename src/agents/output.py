"""OutputAgent: document generation and translation.

Subgraph flow:
  doc_generate → translate_output
"""

import logging

from langgraph.graph import StateGraph, END

from src.state import RequirementsState
from src.nodes.doc_generate import doc_generate
from src.nodes.translate_output import translate_output

logger = logging.getLogger(__name__)


def build_output_graph() -> StateGraph:
    """Build the output generation subgraph."""
    graph = StateGraph(RequirementsState)

    graph.add_node("doc_generate", doc_generate)
    graph.add_node("translate_output", translate_output)

    graph.set_entry_point("doc_generate")

    graph.add_edge("doc_generate", "translate_output")
    graph.add_edge("translate_output", END)

    logger.info("OutputAgent subgraph built")
    return graph
