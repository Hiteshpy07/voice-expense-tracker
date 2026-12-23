from pathlib import Path

from sarvamai.core.api_error import ApiError

from .tts import get_sarvam_client

#this file crete the audio path or tkae sthe live audio to text and pass it to llm for furtther details 

# Path=''
# there will tbe to ways of audio input -
# 1.  tkae the saved audio from temporary files(logic is when we pass the audio ist wil be stored in temp folder for testing )
# 2.or take live audio as bytes via fast api
# here the sarvam client expects an open file or (filename, bytes), not a Path object

async def transcribe_audio(
    source: Path | bytes,
    *,
    filename: str = "voice.wav",
    language_code: str = "od-IN",
    mode: str = "codemix",
    model: str = "saaras:v4",
    keyterms: list[str] | None = None,
) -> str:
    """Transcribe Odia/code-mixed speech from a file Path or raw audio bytes."""
    client = get_sarvam_client()
    common_kwargs = {
        "language_code": language_code,
        "model": model,
        "mode": mode,
        "keyterms": keyterms,
    }

    try:
        if isinstance(source, Path):
            if not source.exists():
                raise FileNotFoundError(f"Audio file not found: {source}")
            with open(source, "rb") as audio_file:
                response = await client.speech_to_text.transcribe(
                    file=audio_file,
                    **common_kwargs,
                )
        else:
            if not source:
                raise ValueError("Audio bytes cannot be empty.")
            response = await client.speech_to_text.transcribe(
                file=(filename, source, "audio/wav"),
                **common_kwargs,
            )
    except ApiError as exc:
        raise RuntimeError(f"Sarvam STT error [{exc.status_code}]: {exc.body}") from exc

    return response.transcript.strip()
