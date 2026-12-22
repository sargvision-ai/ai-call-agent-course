"""Checks the two help tools: the setup doctor and catch-up.

    python tests/test_helpers.py
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

COURSE = Path(__file__).resolve().parent.parent
passed = 0


def run(*args):
    return subprocess.run([sys.executable, *args], cwd=COURSE, capture_output=True, text=True, timeout=120)


out = run("doctor.py").stdout
assert "Setup doctor" in out and ("All checks passed" in out or "thing(s) to fix" in out), out
assert "SARVAM_API_KEY=" not in out, "The doctor must never print the key"
passed += 1
print("ok    doctor.py runs and never prints the key")

backup = Path(tempfile.mkdtemp())
shutil.copytree(COURSE / "my_agent", backup / "my_agent")
try:
    for chapter in ("3", "7", "10", "12", "15"):
        r = run("checks/catch_up.py", chapter)
        assert "Copied the working answer" in r.stdout, r.stdout + r.stderr
        check = run(f"checks/check_ch{int(chapter):02d}.py")
        assert "checks passed" in check.stdout, check.stdout + check.stderr
        passed += 1
        print(f"ok    catch-up for Chapter {chapter} gives a file that passes its check")
finally:
    shutil.rmtree(COURSE / "my_agent")
    shutil.copytree(backup / "my_agent", COURSE / "my_agent")
    shutil.rmtree(backup)

print(f"\n{passed} checks passed")
