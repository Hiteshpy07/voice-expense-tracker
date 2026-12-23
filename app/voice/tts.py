import os
from pathlib import Path
from dotenv import load_dotenv
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError
from sarvamai.play import save


load_dotenv()


def format_payment(amount_paise:int,owner_name:str,payer_name: str | None = None)->str:
    'this function role is to recieve the payment , convert it into a odia markdown text and sent it for tts'
    # updated the formatting logic , last logic was breaking 

    rupees = amount_paise // 100
    paise = amount_paise % 100
    amount_str = f"{rupees}" if paise == 0 else f"{rupees}.{paise:02d}"

    if payer_name:
        final_odiatxt=f"{payer_name} ଭାଇ, {amount_str} ଟଙ୍କା ମୋଲି ଯାଉ। ଧନ୍ୟବାଦ {owner_name}।"
    else:
        final_odiatxt=f"{amount_str} ଟଙ୍କା ମିଳିଗଲା। ଧନ୍ୟବାଦ {owner_name}।"
    
    return final_odiatxt

def get_sarvam_client() -> AsyncSarvamAI:
    """Create an async Sarvam client using SARVAM_API_KEY from the environment."""
    api_key = os.environ.get("SARVAM_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("SARVAM_API_KEY is not set in environment or .env.")
    return AsyncSarvamAI(api_subscription_key=api_key, timeout=30.0)


async def synthesize_speech(
    text: str,
    out_path: Path,
    speaker: str = "priya",
    language_code: str = "od-IN",
    model: str = "bulbul:v3",
) -> Path:
    """Synthesize plain text via Sarvam Bulbul TTS and save it as a WAV file."""
    clean_text = text.strip()
    if not clean_text:
        raise ValueError("TTS input text cannot be empty.")

    client = get_sarvam_client()
    try:
        response = await client.text_to_speech.convert(
            text=clean_text,
            language_code=language_code,
            model=model,
            speaker=speaker,
        )
    except ApiError as exc:
        raise RuntimeError(f"Sarvam TTS error [{exc.status_code}]: {exc.body}") from exc

    if not getattr(response, "audios", None):
        raise RuntimeError("Sarvam TTS returned no audio chunks.")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    save(response, str(out_path))
    return out_path