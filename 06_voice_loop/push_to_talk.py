"""Chapter 8: your first voice loop.  record -> ears -> brain -> mouth -> play

    python 06_voice_loop/push_to_talk.py              (needs a microphone and speakers)
    python 06_voice_loop/push_to_talk.py --file samples/caller_booking.wav
"""
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                       # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared import config, services                   # noqa: E402
from shared.say import speakable                      # noqa: E402

sys.path.insert(0, str(config.COURSE_DIR / "04_llm_chat"))
from chat import GREETING, SYSTEM_PROMPT               # noqa: E402  (reuse Chapter 6)

SECONDS = 5


def record(seconds: float) -> Path:
    import sounddevice as sd
    import soundfile as sf
    input(f"Press Enter, then speak for {seconds:.0f} seconds...")
    audio = sd.rec(int(seconds * 16000), samplerate=16000, channels=1, dtype="int16")
    sd.wait()
    path = config.output_path("turn.wav")
    sf.write(path, audio, 16000)
    return path


def one_turn(messages: list, wav_path: Path) -> dict:
    times = {}
    t0 = time.perf_counter()
    heard = services.transcribe(wav_path)
    times["ears (STT)"] = time.perf_counter() - t0

    messages.append({"role": "user", "content": heard})
    t0 = time.perf_counter()
    answer = services.chat(messages)["content"]
    times["brain (LLM)"] = time.perf_counter() - t0
    messages.append({"role": "assistant", "content": answer})

    t0 = time.perf_counter()
    reply_wav = services.speak(speakable(answer), config.output_path("answer.wav"))
    times["mouth (TTS)"] = time.perf_counter() - t0

    print(f"Caller: {heard}")
    print(f"Agent:  {answer}")
    services.play(reply_wav)
    return times


def draw_timeline(times: dict) -> Path:
    fig, ax = plt.subplots(figsize=(8, 1.8))
    start = 0.0
    for (stage, seconds), colour in zip(times.items(), ["#1d2c5e", "#d9542a", "#5b6472"]):
        ax.barh(0, seconds, left=start, color=colour)
        ax.text(start + seconds / 2, 0, f"{stage}\n{seconds:.2f} s", ha="center",
                va="center", color="white", fontsize=8)
        start += seconds
    ax.set_yticks([])
    ax.set_xlabel("seconds after you stop talking")
    fig.tight_layout()
    path = config.output_path("turn_timeline.png")
    fig.savefig(path, dpi=150)
    return path


if __name__ == "__main__":
    print(config.mode_banner())
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "assistant", "content": GREETING}]
    print(f"Agent:  {GREETING}")
    if "--file" in sys.argv:
        wav = config.COURSE_DIR / sys.argv[sys.argv.index("--file") + 1]
        times = one_turn(messages, wav)
    else:
        while True:
            times = one_turn(messages, record(SECONDS))
            if input("Another turn? (y/n) ").strip().lower() != "y":
                break
    for stage, seconds in times.items():
        print(f"  {stage:12} {seconds:6.2f} s")
    print(f"  {'total':12} {sum(times.values()):6.2f} s")
    print(f"Saved output/{draw_timeline(times).name}")
