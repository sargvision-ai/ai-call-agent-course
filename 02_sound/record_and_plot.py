"""Chapter 4: sound is numbers.

    python 02_sound/record_and_plot.py                     (uses a sample file)
    python 02_sound/record_and_plot.py --record 3          (records 3 seconds; needs a microphone)
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                     # draw to a file, no window needed
import matplotlib.pyplot as plt          # noqa: E402
import numpy as np                        # noqa: E402
import soundfile as sf                    # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared import config                 # noqa: E402

RATE = 16000                              # 16,000 samples every second

if "--record" in sys.argv:
    seconds = float(sys.argv[sys.argv.index("--record") + 1])
    import sounddevice as sd              # needs a microphone
    print(f"Recording {seconds} seconds... speak now")
    audio = sd.rec(int(seconds * RATE), samplerate=RATE, channels=1, dtype="int16")
    sd.wait()
    audio = audio[:, 0]
    wav_path = config.output_path("my_voice.wav")
    sf.write(wav_path, audio, RATE)
    print(f"Saved {wav_path.name}")
else:
    wav_path = config.SAMPLES_DIR / "caller_hello.wav"
    audio, RATE = sf.read(wav_path, dtype="int16")

seconds = len(audio) / RATE
frame = int(RATE * 0.020)                 # one 20 ms frame
print(f"File: {wav_path.name}")
print(f"Sample rate: {RATE} samples per second")
print(f"Samples: {len(audio)}  ->  {seconds:.2f} seconds")
print(f"One 20 ms frame = {frame} samples, so this file is {len(audio) // frame} frames")
print(f"First 8 samples: {audio[:8].tolist()}")
print(f"Loudest sample: {int(np.abs(audio).max())} (the limit is 32767)")

phone = audio[::2]                        # keep every second sample: 8,000 per second
print(f"As phone audio (8 kHz): {len(phone)} samples, half the numbers for the same time")

fig, (top, bottom) = plt.subplots(2, 1, figsize=(8, 5))
t = np.arange(len(audio)) / RATE
top.plot(t, audio, color="#1d2c5e", linewidth=0.6)
top.set_title("The whole recording", loc="left")
top.set_xlabel("seconds")
start = int(np.argmax(np.abs(audio) > 2000))         # first loud part
zoom = slice(start, start + 80)                       # 80 samples = 5 ms
bottom.plot(t[zoom] * 1000, audio[zoom], color="#dfe3eb")
bottom.scatter(t[zoom] * 1000, audio[zoom], s=10, color="#d9542a", zorder=3)
bottom.set_title("Zoomed in: each dot is one sample", loc="left")
bottom.set_xlabel("milliseconds")
fig.tight_layout()
picture = config.output_path("wave.png")
fig.savefig(picture, dpi=150)
print(f"Saved the picture as output/{picture.name}")
