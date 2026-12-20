"""Chapter 7: mouth. Turn the agent's reply into speech.

    python 05_text_to_speech/speak.py
    python 05_text_to_speech/speak.py "Your own sentence here"
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared import config, services          # noqa: E402
from shared.say import number_to_words, speakable   # noqa: E402

reply = "Deluxe Room 104 is free from 2027-01-12 to 2027-01-14. It is ₹2,500 a night, ₹5,000 in total."
if len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
    reply = sys.argv[1]

print(config.mode_banner())
print("Written for the screen:", reply)
spoken = speakable(reply)
print("Written for the voice: ", spoken)
print("Indian number words:   ", number_to_words(125000), "|", number_to_words(15000000))

started = time.perf_counter()
wav = services.speak(spoken, config.output_path("reply.wav"))
print(f"Saved output/{wav.name} in {time.perf_counter() - started:.2f} s")
if "--play" in sys.argv:
    services.play(wav)
