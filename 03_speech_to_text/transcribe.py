"""Chapter 5: ears. Turn a recording into text.

    python 03_speech_to_text/transcribe.py                 (all sample files)
    python 03_speech_to_text/transcribe.py --live 5        (record 5 s, then transcribe; needs a microphone)
    python 03_speech_to_text/transcribe.py --language hi-IN
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared import config, services        # noqa: E402

language = None
if "--language" in sys.argv:
    language = sys.argv[sys.argv.index("--language") + 1]

print(config.mode_banner())

if "--live" in sys.argv:
    import sounddevice as sd
    import soundfile as sf
    seconds = float(sys.argv[sys.argv.index("--live") + 1])
    print(f"Recording {seconds} seconds... speak now")
    audio = sd.rec(int(seconds * 16000), samplerate=16000, channels=1, dtype="int16")
    sd.wait()
    files = [config.output_path("live.wav")]
    sf.write(files[0], audio, 16000)
else:
    files = sorted(config.SAMPLES_DIR.glob("caller_*.wav"))

for wav in files:
    started = time.perf_counter()
    text = services.transcribe(wav, language=language)
    took = time.perf_counter() - started
    print(f"{wav.name:22} {took:5.2f} s   \"{text}\"")
