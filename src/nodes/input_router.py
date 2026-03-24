"""Route input to the appropriate preprocessing node.

Determines the input type based on which fields are populated in the state:
- audio_path present -> voice input
- document_path present -> document input
- otherwise -> text input (raw_input passed through as raw_text)
"""

from src.state import RequirementsState


async def input_router(state: RequirementsState) -> dict:
    """Route input based on available fields.

    Args:
        state: Current graph state with one of raw_input, audio_path, or document_path.

    Returns:
        Dict with input_type set, and raw_text populated for text input.
    """
    if state.get("audio_path"):
        return {"input_type": "voice"}
    elif state.get("document_path"):
        return {"input_type": "document"}
    else:
        return {"input_type": "text", "raw_text": state.get("raw_input", "")}
