"""Ears, brain and mouth: three small functions used by Chapters 5 to 15.

    transcribe(wav_path)      ears   speech -> text
    chat(messages, tools)     brain  text -> reply (or a tool request)
    speak(text, out_path)     mouth  text -> speech (a WAV file)

Each function has a live version (Sarvam AI over the internet) and a
practice version (no internet). config.use_mock() decides which one runs.
"""
import base64
import json
import math
import struct
import wave
from pathlib import Path

from shared import config

_client = None


def _sarvam():
    """Create the Sarvam client once and reuse it."""
    global _client
    if _client is None:
        from sarvamai import SarvamAI
        _client = SarvamAI(api_subscription_key=config.api_key())
    return _client


# ----------------------------------------------------------------- ears
def transcribe(wav_path, language: str | None = None) -> str:
    wav_path = Path(wav_path)
    if config.use_mock():
        sidecar = wav_path.with_suffix(".txt")
        if sidecar.exists():
            return sidecar.read_text(encoding="utf-8").strip()
        return "(practice mode: no transcript saved for this file)"
    with open(wav_path, "rb") as audio:
        result = _sarvam().speech_to_text.transcribe(
            file=audio,
            model=config.STT_MODEL,
            mode="transcribe",
            language_code=language or config.LANGUAGE,
        )
    return result.transcript


# ---------------------------------------------------------------- brain
def chat(messages: list, tools: list | None = None, temperature: float = 0.2) -> dict:
    """Send the conversation to the LLM.

    Returns {"content": str, "tool_calls": [{"id", "name", "arguments"}]}.
    """
    if config.use_mock():
        from shared.mock_brain import mock_reply
        return mock_reply(messages, tools)

    kwargs = {"model": config.LLM_MODEL, "messages": messages, "temperature": temperature}
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"
    response = _sarvam().chat.completions(**kwargs)
    message = response.choices[0].message
    calls = []
    for call in getattr(message, "tool_calls", None) or []:
        args = call.function.arguments
        calls.append({
            "id": call.id,
            "name": call.function.name,
            "arguments": json.loads(args) if isinstance(args, str) else (args or {}),
        })
    return {"content": message.content or "", "tool_calls": calls}


def assistant_message(reply: dict) -> dict:
    """Turn a chat() reply into a message we can add to the history."""
    message = {"role": "assistant", "content": reply["content"]}
    if reply["tool_calls"]:
        message["tool_calls"] = [
            {"id": c["id"], "type": "function",
             "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}}
            for c in reply["tool_calls"]
        ]
    return message


# ---------------------------------------------------------------- mouth
def speak(text: str, out_path, language: str | None = None) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if config.use_mock():
        _write_practice_audio(text, out_path)
        return out_path
    result = _sarvam().text_to_speech.convert(
        text=text,
        target_language_code=language or config.LANGUAGE,
        speaker=config.TTS_VOICE,
        model=config.TTS_MODEL,
        speech_sample_rate=16000,
    )
    out_path.write_bytes(base64.b64decode("".join(result.audios)))
    return out_path


def _write_practice_audio(text: str, out_path: Path, rate: int = 16000) -> None:
    """Practice mode: one soft beep per word, so you can still 'hear' a reply."""
    frames = bytearray()
    for _ in text.split():
        for i in range(int(rate * 0.12)):                     # 120 ms tone
            frames += struct.pack("<h", int(6000 * math.sin(2 * math.pi * 440 * i / rate)))
        frames += b"\x00\x00" * int(rate * 0.08)              # 80 ms pause
    with wave.open(str(out_path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(bytes(frames))


def play(wav_path) -> None:
    """Play a WAV file on the speakers, if the computer has them."""
    try:
        import sounddevice as sd
        import soundfile as sf
        data, rate = sf.read(str(wav_path))
        sd.play(data, rate)
        sd.wait()
    except Exception as error:          # no speaker, or sounddevice not installed
        print(f"(could not play sound here: {error.__class__.__name__}; open {wav_path} to listen)")
