"""PreprocessingAgent: input routing, voice/document parsing, language detection.

Subgraph flow:
  input_router → voice_transcribe / document_parse / language_detect → language_detect
"""

import logging

from langgraph.graph import StateGraph, END

from src.state import RequirementsState
from src.nodes.input_router import input_router
from src.nodes.voice_transcribe import voice_transcribe
from src.nodes.document_parse import document_parse
from src.nodes.language_detect import language_detect

logger = logging.getLogger(__name__)


def build_preprocessing_graph() -> StateGraph:
    """Build the preprocessing subgraph."""
    graph = StateGraph(RequirementsState)

    graph.add_node("input_router", input_router)
    graph.add_node("voice_transcribe", voice_transcribe)
    graph.add_node("document_parse", document_parse)
    graph.add_node("language_detect", language_detect)

    graph.set_entry_point("input_router")

    def route_input(state: RequirementsState) -> str:
        input_type = state["input_type"]
        if input_type == "voice":
            return "voice_transcribe"
        elif input_type == "document":
            return "document_parse"
        else:
            return "language_detect"

    graph.add_conditional_edges(
        "input_router",
        route_input,
        {
            "voice_transcribe": "voice_transcribe",
            "document_parse": "document_parse",
            "language_detect": "language_detect",
        },
    )

    graph.add_edge("voice_transcribe", "language_detect")
    graph.add_edge("document_parse", "language_detect")
    graph.add_edge("language_detect", END)

    logger.info("PreprocessingAgent subgraph built")
    return graph
