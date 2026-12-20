"""Create the sample caller recordings used in Chapters 4 to 13.

Live mode (real key): an Indian English voice reads each line, so the
files are real speech. Practice mode: each file is a placeholder sound
(a hum shaped like speech), and the matching .txt file holds the words.

    python samples/make_samples.py
"""
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared import config, services  # noqa: E402

LINES = {
    "caller_hello": "Hello, is this Hotel Kanchan?",
    "caller_booking": "I need a deluxe room from 12 January to 14 January for two people.",
    "caller_name": "My name is Riya Sharma, last four digits 4821.",
    "caller_hinglish": "Haan, mujhe ek deluxe room chahiye, twelve January se fourteen January tak.",
}


def placeholder(text: str, path: Path, rate: int = 16000) -> None:
    """A hum that rises and falls like speech: one 'syllable' per vowel group."""
    rng = np.random.default_rng(7)
    pieces = []
    for word in text.split():
        for _ in range(max(1, sum(ch in "aeiouAEIOU" for ch in word))):
            n = int(rate * rng.uniform(0.10, 0.18))
            t = np.arange(n) / rate
            pitch = rng.uniform(140, 220)
            envelope = np.sin(np.pi * np.arange(n) / n)
            voice = sum(np.sin(2 * np.pi * pitch * k * t) / k for k in range(1, 6))
            pieces.append(0.25 * envelope * voice)
        pieces.append(np.zeros(int(rate * 0.06)))
    audio = np.concatenate([np.zeros(int(rate * 0.2)), *pieces, np.zeros(int(rate * 0.2))])
    audio += 0.004 * rng.standard_normal(len(audio))          # a little room noise
    samples = (np.clip(audio, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(samples.tobytes())


if __name__ == "__main__":
    print(config.mode_banner())
    folder = Path(__file__).resolve().parent
    for name, text in LINES.items():
        wav = folder / f"{name}.wav"
        if config.use_mock():
            placeholder(text, wav)
        else:
            services.speak(text, wav, language="hi-IN" if "mujhe" in text else None)
        (folder / f"{name}.txt").write_text(text + "\n", encoding="utf-8")
        print(f"  wrote {wav.name}  ({text})")
