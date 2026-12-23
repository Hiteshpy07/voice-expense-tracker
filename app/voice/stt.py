from .tts import get_sarvam_client

#this file crete the audio path or tkae sthe live audio to text and pass it to llm for furtther details 

Path=''
async def transcribe_audio(
    audio_path: Path,
    *,
    language_code: str = "od-IN",
    mode: str = "codemix",
    model: str = "saaras:v4",
    keyterms: list[str] | None = None,
) -> str:
    client=get_sarvam_client()
    client.audio.transcribe(
        audio=audio_path,
        language_code=language_code,
        model=model,
        mode=mode,
        keyterms=keyterms,
    )           