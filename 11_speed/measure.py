"""Chapter 13: make it fast. Time each stage of one turn, several times.

    python 11_speed/measure.py              (3 runs on a sample recording)
    python 11_speed/measure.py --runs 5

In practice mode the numbers only measure your own computer, because no
cloud service is called. Run it with a real key to see real delays.
"""
import statistics
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                     # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared import config, services               # noqa: E402
from shared.say import speakable                   # noqa: E402

sys.path.insert(0, str(config.COURSE_DIR / "04_llm_chat"))
from chat import SYSTEM_PROMPT                     # noqa: E402

RUNS = int(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else 3
SAMPLE = config.SAMPLES_DIR / "caller_booking.wav"
LONG = ("Thank you so much for calling. I would be very happy to help you today. "
        "Let me tell you about all of our rooms and prices in detail before you decide.")
SHORT = "Deluxe is ₹2,500 a night."


def timed(function, *args):
    start = time.perf_counter()
    result = function(*args)
    return result, time.perf_counter() - start


def one_run():
    heard, t_stt = timed(services.transcribe, SAMPLE)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": heard}]
    reply, t_llm = timed(services.chat, messages)
    _, t_tts = timed(services.speak, speakable(reply["content"]), config.output_path("speed.wav"))
    return {"STT": t_stt, "LLM": t_llm, "TTS": t_tts}


if __name__ == "__main__":
    print(config.mode_banner())
    print(f"Timing {RUNS} turns using {SAMPLE.name}\n")
    runs = [one_run() for _ in range(RUNS)]
    print(f"{'stage':6} {'median':>8} {'slowest':>8}")
    medians = {}
    for stage in ("STT", "LLM", "TTS"):
        values = [r[stage] for r in runs]
        medians[stage] = statistics.median(values)
        print(f"{stage:6} {medians[stage]:7.3f}s {max(values):7.3f}s")
    total = sum(medians.values())
    print(f"{'total':6} {total:7.3f}s   <- the caller waits this long after they stop talking")

    _, t_long = timed(services.speak, speakable(LONG), config.output_path("long.wav"))
    _, t_short = timed(services.speak, speakable(SHORT), config.output_path("short.wav"))
    print(f"\nShort reply ({len(SHORT)} characters) took {t_short:.3f}s to voice")
    print(f"Long reply  ({len(LONG)} characters) took {t_long:.3f}s to voice")

    fig, ax = plt.subplots(figsize=(8, 1.6))
    left = 0.0
    for (stage, seconds), colour in zip(medians.items(), ["#1d2c5e", "#d9542a", "#5b6472"]):
        ax.barh(0, seconds, left=left, color=colour, label=f"{stage} {seconds:.2f}s")
        left += seconds
    ax.set_yticks([])
    ax.set_xlabel("seconds (median of the runs)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.45), ncol=3, frameon=False)
    fig.tight_layout()
    fig.savefig(config.output_path("speed.png"), dpi=150)
    print("Saved output/speed.png")
    if config.use_mock():
        print("Practice mode: these times are your computer only. Real cloud calls take longer.")
