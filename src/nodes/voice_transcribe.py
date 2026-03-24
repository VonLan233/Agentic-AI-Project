"""Transcribe audio input using OpenAI Whisper API or local faster-whisper.

Supports Chinese, English, and Malay voice input.
The transcribed text is stored in raw_text for downstream processing.

When OPENAI_API_KEY is set, the OpenAI Whisper API is used.
Otherwise, falls back to local faster-whisper for offline transcription.
"""

import os
import logging

from src.state import RequirementsState

logger = logging.getLogger(__name__)


async def _transcribe_openai(audio_path: str) -> str:
    """Transcribe using the OpenAI Whisper API."""
    import openai

    client = openai.AsyncOpenAI()
    whisper_model = os.getenv("WHISPER_MODEL", "whisper-1")

    with open(audio_path, "rb") as audio_file:
        transcript = await client.audio.transcriptions.create(
            model=whisper_model,
            file=audio_file,
            response_format="text",
        )
    return transcript


def _transcribe_local(audio_path: str) -> str:
    """Transcribe using local faster-whisper model."""
    from faster_whisper import WhisperModel

    model_size = os.getenv("LOCAL_WHISPER_MODEL", "base")
    logger.info("Loading local faster-whisper model: %s", model_size)
    model = WhisperModel(model_size, compute_type="int8")

    segments, info = model.transcribe(audio_path)
    logger.info("Detected language: %s (prob %.2f)", info.language, info.language_probability)

    transcript = "".join(segment.text for segment in segments)
    return transcript


async def voice_transcribe(state: RequirementsState) -> dict:
    """Transcribe an audio file using OpenAI Whisper API or local faster-whisper.

    Falls back to local faster-whisper when OPENAI_API_KEY is not set.

    Args:
        state: Current graph state with audio_path set.

    Returns:
        Dict with raw_text containing the transcription.

    Raises:
        FileNotFoundError: If the audio file does not exist.
        RuntimeError: If no transcription backend is available.
    """
    audio_path = state["audio_path"]

    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    logger.info("Transcribing audio file: %s", audio_path)

    if os.getenv("OPENAI_API_KEY"):
        logger.info("Using OpenAI Whisper API")
        transcript = await _transcribe_openai(audio_path)
    else:
        try:
            import faster_whisper  # noqa: F401
        except ImportError:
            raise RuntimeError(
                "No transcription backend available. Either set OPENAI_API_KEY "
                "for the OpenAI Whisper API, or install faster-whisper: "
                "pip install faster-whisper"
            )
        logger.info("OPENAI_API_KEY not set, using local faster-whisper")
        transcript = _transcribe_local(audio_path)

    logger.info("Transcription complete. Length: %d chars", len(transcript))
    return {"raw_text": transcript}
