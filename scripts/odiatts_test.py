#test file fo rodia text to speecvh with sarvam bubulv3 model

#first direect implementatijn , from oth eofficial module , but later use openrouter, langgraph to manage states

from __future__ import annotations

import argparse
import asyncio
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError
from sarvamai.play import save

DEFAULT_TEXT = "ରାଜେଶ ଭାଇ, ୫୦ ଟଙ୍କା ମିଳିଗଲା। ଧନ୍ୟବାଦ ହିତେଶ ବାବୁ।"
DEFAULT_LANGUAGE_CODE = "od-IN"
DEFAULT_MODEL = "bulbul:v3"
DEFAULT_SPEAKER = "priya"
DEFAULT_OUTPUT = Path("output/odia_test.wav")


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for the Odia TTS smoke test."""
    parser = argparse.ArgumentParser(
        description="Generate and locally play an Odia WAV via Sarvam Bulbul TTS."
    )
    parser.add_argument("--text", default=DEFAULT_TEXT, help="Plain-text speech input.")
    parser.add_argument(
        "--language-code",
        default=DEFAULT_LANGUAGE_CODE,
        help="BCP-47 language code (default: od-IN).",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help="Sarvam TTS model (default: bulbul:v3).",
    )
    parser.add_argument(
        "--speaker",
        default=DEFAULT_SPEAKER,
        help="Speaker voice ID compatible with the chosen model (default: priya).",
    )
    parser.add_argument(
        "--pace",
        type=float,
        default=None,
        help="Optional speech pace multiplier.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output WAV file path (default: output/odia_test.wav).",
    )
    parser.add_argument(
        "--no-play",
        action="store_true",
        help="Generate and save the WAV file without playing audio.",
    )
    return parser.parse_args()


def play_wav(path: Path) -> None:
    """Play a WAV file using the first available system audio player."""
    candidates: list[list[str]] = [
        ["afplay", str(path)],
        ["ffplay", "-autoexit", "-nodisp", "-loglevel", "error", str(path)],
        ["paplay", str(path)],
        ["aplay", str(path)],
    ]
    for cmd in candidates:
        if shutil.which(cmd[0]):
            subprocess.run(cmd, check=True)
            return
    raise RuntimeError(
        "No supported audio player found (tried afplay, ffplay, paplay, aplay). "
        "Re-run with --no-play and open the saved WAV manually."
    )


async def synthesize_odia_wav(args: argparse.Namespace) -> int:
    """Call Sarvam AsyncSarvamAI TTS, save the WAV, and optionally play it."""
    load_dotenv()
    api_key = os.environ.get("SARVAM_API_KEY", "").strip()
    if not api_key:
        print(
            "Error: SARVAM_API_KEY is not set. Copy .env.example to .env and add your key.",
            file=sys.stderr,
        )
        return 1

    client = AsyncSarvamAI(api_subscription_key=api_key, timeout=30.0)
    kwargs: dict[str, object] = {
        "text": args.text,
        "language_code": args.language_code,
        "model": args.model,
        "speaker": args.speaker,
    }
    if args.pace is not None:
        kwargs["pace"] = args.pace

    started = time.perf_counter()
    try:
        response = await client.text_to_speech.convert(**kwargs)
    except ApiError as exc:
        print(f"Sarvam API error [{exc.status_code}]: {exc.body}", file=sys.stderr)
        return 1
    latency_ms = (time.perf_counter() - started) * 1000.0

    if not getattr(response, "audios", None):
        print("Error: Sarvam API returned no audio chunks.", file=sys.stderr)
        return 1

    args.out.parent.mkdir(parents=True, exist_ok=True)
    save(response, str(args.out))

    size_bytes = args.out.stat().st_size
    request_id = getattr(response, "request_id", None) or "n/a"
    print(f"Request ID : {request_id}")
    print(f"Model      : {args.model} ({args.language_code}, speaker={args.speaker})")
    print(f"TTS Latency: {latency_ms:.0f} ms")
    print(f"Saved WAV  : {args.out} ({size_bytes} bytes)")

    if not args.no_play:
        try:
            play_wav(args.out)
        except (RuntimeError, subprocess.CalledProcessError) as exc:
            print(f"Audio playback warning: {exc}", file=sys.stderr)
            return 1

    return 0


def main() -> int:
    """CLI entrypoint."""
    args = parse_args()
    return asyncio.run(synthesize_odia_wav(args))


if __name__ == "__main__":
    raise SystemExit(main())