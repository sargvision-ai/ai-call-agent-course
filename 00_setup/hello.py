"""Chapter 2: check that your computer is ready.

Run it from the course folder:
    python 00_setup/hello.py
"""
import importlib.util
import os
import sys
from pathlib import Path

COURSE_DIR = Path(__file__).resolve().parent.parent
PACKAGES = ["dotenv", "numpy", "matplotlib", "soundfile", "sarvamai", "pipecat"]

print("Namaste! This is your first Python program.")
print(f"Python version: {sys.version.split()[0]}")

ok = True
if sys.version_info < (3, 11):
    print("  Problem: this course needs Python 3.11 or newer. See Chapter 2.1.")
    ok = False

for name in PACKAGES:
    found = importlib.util.find_spec(name) is not None
    print(f"  {'found  ' if found else 'MISSING'}  {name}")
    ok = ok and found

env_file = COURSE_DIR / ".env"
if env_file.exists():
    from dotenv import load_dotenv
    load_dotenv(env_file)
    key = os.getenv("SARVAM_API_KEY", "")
    if key and key.lower() not in {"mock", "your-key-here"}:
        print(f"  .env found, key ends in ...{key[-4:]} (the rest stays hidden)")
    else:
        print("  .env found, no real key yet: the course will run in practice mode")
else:
    print("  No .env file yet: copy .env.example to .env (Chapter 2.3)")

print("You are ready for Chapter 3." if ok else "Fix the lines marked above, then run this again.")
