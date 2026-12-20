"""Settings shared by every chapter.

Keys come from the .env file in the course folder. If there is no key,
or you run a script with --mock, the course uses "practice mode":
no internet calls, no cost, and fixed sample answers.
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

COURSE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = COURSE_DIR / "data"
SAMPLES_DIR = COURSE_DIR / "samples"
OUTPUT_DIR = COURSE_DIR / "output"

load_dotenv(COURSE_DIR / ".env")

# Model names live in one place so you can change them later.
STT_MODEL = os.getenv("STT_MODEL", "saaras:v3")          # speech-to-text (files)
LLM_MODEL = os.getenv("LLM_MODEL", "sarvam-105b")        # the brain
TTS_MODEL = os.getenv("TTS_MODEL", "bulbul:v4-flash")    # text-to-speech
TTS_VOICE = os.getenv("TTS_VOICE", "simran_en_customer")
LANGUAGE = os.getenv("LANGUAGE", "en-IN")                # Indian English


def api_key() -> str:
    return os.getenv("SARVAM_API_KEY", "").strip()


def use_mock() -> bool:
    """True when we should not call the internet."""
    if "--mock" in sys.argv:
        return True
    key = api_key()
    return key == "" or key.lower() in {"mock", "your-key-here"}


def mode_banner() -> str:
    if use_mock():
        return "[practice mode: no internet, no cost, sample answers]"
    return f"[live mode: Sarvam AI, key ending ...{api_key()[-4:]}]"


def output_path(name: str) -> Path:
    OUTPUT_DIR.mkdir(exist_ok=True)
    return OUTPUT_DIR / name
