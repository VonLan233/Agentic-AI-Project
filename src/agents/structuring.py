"""StructuringAgent: requirement splitting, structuring, and classification.

Subgraph flow:
  req_splitter → req_structurer → req_classifier
"""

import logging

from langgraph.graph import StateGraph, END

from src.state import RequirementsState
from src.nodes.req_splitter import req_splitter
from src.nodes.req_structurer import req_structurer
from src.nodes.req_classifier import req_classifier

logger = logging.getLogger(__name__)


def build_structuring_graph() -> StateGraph:
    """Build the structuring subgraph."""
    graph = StateGraph(RequirementsState)

    graph.add_node("req_splitter", req_splitter)
    graph.add_node("req_structurer", req_structurer)
    graph.add_node("req_classifier", req_classifier)

    graph.set_entry_point("req_splitter")

    graph.add_edge("req_splitter", "req_structurer")
    graph.add_edge("req_structurer", "req_classifier")
    graph.add_edge("req_classifier", END)

    logger.info("StructuringAgent subgraph built")
    return graph
