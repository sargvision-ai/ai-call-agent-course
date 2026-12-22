"""Run every script that works without a microphone, and write tests/test_log.txt.

    python tests/run_all.py
"""
import os
import platform
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

COURSE = Path(__file__).resolve().parent.parent
LOG = COURSE / "tests" / "test_log.txt"

# (command, text that must appear in the output)
STEPS = [
    ("samples/make_samples.py --mock", "wrote caller_booking.wav"),
    ("00_setup/hello.py", "You are ready for Chapter 3."),
    ("01_python_basics/basics.py", "Room 104: 2500 rupees a night"),
    ("02_sound/record_and_plot.py", "Saved the picture as output/wave.png"),
    ("03_speech_to_text/transcribe.py --mock", "caller_hinglish.wav"),
    ("04_llm_chat/chat.py --demo --mock", "I do not have that information"),
    ("05_text_to_speech/speak.py --mock", "two thousand five hundred rupees"),
    ("06_voice_loop/push_to_talk.py --mock --file samples/caller_booking.wav", "Saved output/turn_timeline.png"),
    ("07_realtime_agent/agent.py --check", "Pipeline built"),
    ("08_tools_booking/agent_booking.py --demo --mock", "Room 104 was just taken"),
    ("08_tools_booking/agent_booking.py --pg --demo --mock", "GN-1001"),
    ("09_memory/agent_memory.py --demo --mock", "Welcome back, Riya Sharma"),
    ("10_safety/agent_safe.py --demo --mock", "Not booked. Read the details back"),
    ("11_speed/measure.py --mock", "Saved output/speed.png"),
    ("13_capstone_events/agent_events.py --demo --mock", "Booking id EV-1001"),
    ("tests/test_rules.py", "16 checks passed"),
    ("tests/test_call_flows.py", "49 checks passed"),
    ("tests/test_phone.py", "3 checks passed"),
    ("tests/test_helpers.py", "6 checks passed"),
    ("10_safety/test_calls.py", "Score: 10 of 10 test calls passed"),
    ("checks/check_ch03.py --reference", "All 5 checks passed"),
    ("checks/check_ch07.py --reference", "All 5 checks passed"),
    ("checks/check_ch10.py --reference", "All 7 checks passed"),
    ("checks/check_ch12.py --reference", "All 7 checks passed"),
    ("checks/check_ch15.py --reference", "All 8 checks passed"),
]


def run(command: str, env: dict) -> tuple[bool, str, float]:
    started = time.perf_counter()
    result = subprocess.run([sys.executable, *command.split()], cwd=COURSE, env=env,
                            capture_output=True, text=True, encoding="utf-8", timeout=180)
    return result.returncode == 0, result.stdout + result.stderr, time.perf_counter() - started


def browser_room(env: dict) -> tuple[bool, str]:
    """Start the Chapter 9 agent and check the test room page loads."""
    server = subprocess.Popen([sys.executable, "07_realtime_agent/agent.py"], cwd=COURSE, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            time.sleep(1)
            try:
                page = urllib.request.urlopen("http://localhost:7860/client/", timeout=3).read().decode()
                return "Pipecat UI" in page, "GET http://localhost:7860/client/ -> 200, Pipecat UI"
            except OSError:
                continue
        return False, "server did not answer within 40 s"
    finally:
        server.terminate()
        server.wait(timeout=10)


if __name__ == "__main__":
    env = {**os.environ, "PYTHONWARNINGS": "ignore", "SARVAM_API_KEY": "mock", "PYTHONIOENCODING": "utf-8"}
    lines = [f"Test run {datetime.now():%Y-%m-%d %H:%M}  |  Python {platform.python_version()}  |  "
             f"{platform.system()}  |  practice mode (no network)", ""]
    failures = 0
    for command, expected in STEPS:
        step_env = {**env, "SARVAM_API_KEY": "sk_test_offline"} if "--check" in command else env
        ok, output, seconds = run(command, step_env)
        ok = ok and expected in output
        failures += not ok
        lines.append(f"{'PASS' if ok else 'FAIL'}  {seconds:5.1f}s  python {command}")
        if not ok:
            lines.append("      " + output.strip().replace("\n", "\n      ")[-1500:])
    ok, note = browser_room({**env, "SARVAM_API_KEY": "sk_test_offline"})
    failures += not ok
    lines.append(f"{'PASS' if ok else 'FAIL'}  browser test room starts ({note})")
    lines.append("")
    lines.append(f"{len(STEPS) + 1 - failures} of {len(STEPS) + 1} passed")
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    sys.exit(1 if failures else 0)
