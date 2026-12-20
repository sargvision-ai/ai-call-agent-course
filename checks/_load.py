"""Helper: load the student's file, or the reference answer with --reference."""
import importlib.util
import sys
from pathlib import Path

COURSE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(COURSE))
if "--mock" not in sys.argv:
    sys.argv.append("--mock")              # checks never use the internet or credit


def load(mine: str, reference: str):
    path = COURSE / (reference if "--reference" in sys.argv else mine)
    if not path.exists():
        raise SystemExit(f"Not found: {path.relative_to(COURSE)}\n"
                         f"Ask your AI coding partner to create it (see the prompt card), then run this again.")
    spec = importlib.util.spec_from_file_location(path.stem + "_under_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    print(f"Checking {path.relative_to(COURSE)}\n")
    return module


passed = 0


def check(label, test):
    """Run one check. test is a function that returns True, or raises."""
    global passed
    try:
        ok = test()
    except Exception as error:                     # show the student what broke
        ok = False
        label += f"   ({error.__class__.__name__}: {error})"
    if not ok:
        print(f"NOT YET  {label}")
        raise SystemExit("\nOne check failed. Show this message to your AI coding partner and ask it to fix the code.")
    passed += 1
    print(f"ok       {label}")


def done(name):
    print(f"\nAll {passed} checks passed. Done: {name}.")
