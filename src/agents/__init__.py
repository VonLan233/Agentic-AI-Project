"""Multi-agent subgraphs for the requirements analysis pipeline.

Each agent is a compiled LangGraph subgraph that handles one phase:
- PreprocessingAgent: input routing, parsing, language detection
- StructuringAgent: splitting, structuring, classification
- QualityAgent: parallel quality checks + merge
- OutputAgent: document generation + translation
"""

from src.agents.preprocessing import build_preprocessing_graph
from src.agents.structuring import build_structuring_graph
from src.agents.quality import build_quality_graph
from src.agents.output import build_output_graph

__all__ = [
    "build_preprocessing_graph",
    "build_structuring_graph",
    "build_quality_graph",
    "build_output_graph",
]
