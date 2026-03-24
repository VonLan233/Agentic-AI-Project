"""Supervisor graph that orchestrates 4 agent subgraphs.

Architecture:
  PreprocessingAgent → StructuringAgent → QualityAgent → OutputAgent → END

Each agent is a compiled LangGraph subgraph:
- PreprocessingAgent: input_router → voice/doc/text → language_detect
- StructuringAgent: req_splitter → req_structurer → req_classifier
- QualityAgent: ambiguity ‖ conflict ‖ completeness → quality_merge
- OutputAgent: doc_generate → translate_output
"""

import logging

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from src.state import RequirementsState
from src.agents.preprocessing import build_preprocessing_graph
from src.agents.structuring import build_structuring_graph
from src.agents.quality import build_quality_graph
from src.agents.output import build_output_graph

logger = logging.getLogger(__name__)


def build_graph() -> StateGraph:
    """Build the supervisor graph that chains 4 agent subgraphs.

    Returns:
        An uncompiled StateGraph ready for compilation.
    """
    # Compile each agent subgraph
    preprocessing = build_preprocessing_graph().compile()
    structuring = build_structuring_graph().compile()
    quality = build_quality_graph().compile()
    output = build_output_graph().compile()

    # Supervisor graph
    supervisor = StateGraph(RequirementsState)

    supervisor.add_node("preprocessing", preprocessing)
    supervisor.add_node("structuring", structuring)
    supervisor.add_node("quality", quality)
    supervisor.add_node("output", output)

    supervisor.set_entry_point("preprocessing")

    supervisor.add_edge("preprocessing", "structuring")
    supervisor.add_edge("structuring", "quality")
    supervisor.add_edge("quality", "output")
    supervisor.add_edge("output", END)

    logger.info("Supervisor graph built with 4 agent subgraphs")
    return supervisor


def compile_graph(checkpointer=None):
    """Compile the graph with an optional checkpointer.

    Args:
        checkpointer: LangGraph checkpointer for state persistence.
            Defaults to MemorySaver for in-memory checkpointing.

    Returns:
        A compiled LangGraph application ready for invocation.
    """
    graph = build_graph()
    if checkpointer is None:
        checkpointer = MemorySaver()
    return graph.compile(checkpointer=checkpointer)


def get_app():
    """Get a compiled graph instance (lazy initialization)."""
    return compile_graph()
