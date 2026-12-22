"""The setup doctor: checks your computer and tells you how to fix problems.

    python doctor.py

Run it from the course folder whenever something doesn't work. It never
prints your secret key and never uses your credit.
"""
import importlib
import importlib.util
import os
import platform
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
problems = 0
warnings = 0


def ok(text):
    print(f"  OK    {text}")


def warn(text, fix):
    global warnings
    warnings += 1
    print(f"  NOTE  {text}\n        → {fix}")


def bad(text, fix):
    global problems
    problems += 1
    print(f"  FIX   {text}\n        → {fix}")


print("\nSetup doctor\n")

# 1. Python version
v = sys.version_info
if v >= (3, 11):
    ok(f"Python {v.major}.{v.minor} ({platform.system()})")
else:
    bad(f"Python {v.major}.{v.minor} is too old; the course needs 3.11 or newer.",
        "Install Python 3.12 from python.org (Chapter 2.2), then make a new toolbox (2.3).")

# 2. Standing in the course folder
if (Path.cwd() / "requirements.txt").exists() and (Path.cwd() / "shared").is_dir():
    ok("The terminal is in the course folder")
else:
    bad(f"The terminal is in {Path.cwd()}, not in the course folder.",
        f"Type: cd \"{HERE}\"   (or use File → Open Folder in VS Code, then open a new terminal)")

# 3. Toolbox (virtual environment) switched on
if sys.prefix != getattr(sys, "base_prefix", sys.prefix):
    ok("The toolbox (virtual environment) is switched on")
else:
    warn("The toolbox (virtual environment) is not switched on.",
         "Windows: .venv\\Scripts\\activate    Mac/Linux: source .venv/bin/activate   (Chapter 2.3)")

# 4. Packages
packages = [("pipecat", "pipecat-ai"), ("sarvamai", "sarvamai"), ("dotenv", "python-dotenv"),
            ("numpy", "numpy"), ("soundfile", "soundfile"), ("matplotlib", "matplotlib")]
missing = []
for module, name in packages:
    if importlib.util.find_spec(module) is None:     # checks it is installed, without loading it
        missing.append(name)
if missing:
    bad("Missing packages: " + ", ".join(missing),
        "Switch on the toolbox, then run: pip install -r requirements.txt")
else:
    ok("All course packages are installed")

# 5. The .env file (the value of the key is never printed)
env = HERE / ".env"
if not env.exists():
    bad("There is no .env file.",
        "Copy .env.example to .env (Chapter 2.4). Leave the key as mock for practice mode.")
else:
    key_line = None
    for number, line in enumerate(env.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if line.strip().startswith("SARVAM_API_KEY"):
            key_line = (number, line)
    if key_line is None:
        bad("The .env file has no SARVAM_API_KEY line.",
            "Copy the line SARVAM_API_KEY=mock from .env.example into .env.")
    else:
        number, line = key_line
        name, _, value = line.partition("=")
        if name != name.strip() or value != value.strip():
            bad(f"Line {number} of .env has spaces around the = sign.",
                "Write it with no spaces: SARVAM_API_KEY=your-key")
        elif value.strip().startswith(("'", '"')):
            bad(f"Line {number} of .env puts the key in quotes.",
                "Remove the quote marks around the key.")
        elif value.strip() == "mock":
            ok("Key is set to mock: practice mode (free, no internet)")
        elif len(value.strip()) < 20:
            warn(f"The key on line {number} of .env looks too short to be real.",
                 "Ask the adult to copy the whole key again from the Sarvam dashboard.")
        else:
            ok(f"A real key is set (ends in ...{value.strip()[-4:]}). Live mode will use credit.")
    git_ignore = HERE / ".gitignore"
    if (HERE / ".git").exists() and (not git_ignore.exists() or ".env" not in git_ignore.read_text()):
        bad("This folder is a Git project, and .env is not in .gitignore.",
            "Add a line .env to .gitignore before you push anything, so the key never goes online.")

# 6. Microphone
try:
    import sounddevice
    inputs = [d for d in sounddevice.query_devices() if d.get("max_input_channels", 0) > 0]
    if inputs:
        ok(f"Microphone found ({len(inputs)} input device{'s' if len(inputs) > 1 else ''})")
    else:
        warn("No microphone found.",
             "Plug one in, or use the recordings in samples/. Every chapter works without a microphone.")
except Exception:
    warn("Could not check the microphone (sounddevice is not working here).",
         "That's fine: use the recordings in samples/. The browser test room uses Chrome's microphone instead.")

# 7. Port for the browser test room
with socket.socket() as sock:
    busy = sock.connect_ex(("127.0.0.1", 7860)) == 0
if busy:
    warn("Port 7860 is already in use: a test room may still be running.",
         "Find the old terminal window and press Ctrl+C, then start again.")
else:
    ok("Port 7860 is free for the browser test room")

# 8. Internet (only needed for live mode)
try:
    urllib.request.urlopen("https://api.sarvam.ai", timeout=6)
    ok("Sarvam AI can be reached over the internet")
except urllib.error.HTTPError:
    ok("Sarvam AI can be reached over the internet")
except Exception:
    warn("Sarvam AI could not be reached.",
         "Live mode needs the internet. A school network may block it; practice mode still works.")

# 9. Output folder can be written
try:
    (HERE / "output").mkdir(exist_ok=True)
    test = HERE / "output" / ".doctor"
    test.write_text("ok")
    test.unlink()
    ok("The output folder can be written")
except Exception:
    bad("Can't write to the output folder.",
        "Move the course folder somewhere you own, like Documents, and open it again.")

print()
if problems:
    print(f"{problems} thing(s) to fix, {warnings} note(s). Fix the FIX lines from the top, then run python doctor.py again.")
else:
    print(f"All checks passed, {warnings} note(s). You're ready.")
