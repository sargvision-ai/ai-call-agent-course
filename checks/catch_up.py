"""Catch up: copy a chapter's working answer into my_agent/ so you can keep going.

    python checks/catch_up.py 10

Your own file is kept: it is renamed to end in .mine before the answer is
copied in. Compare the two later, line by line, to see what was different.
"""
import shutil
import sys
from pathlib import Path

COURSE = Path(__file__).resolve().parent.parent
ANSWERS = {                                   # chapter: (your file, working answer)
    "3": ("my_agent/room_finder.py", "solutions/room_finder.py"),
    "7": ("my_agent/say.py", "shared/say.py"),
    "10": ("my_agent/booking.py", "shared/booking.py"),
    "12": ("my_agent/guards.py", "solutions/guards.py"),
    "15": ("my_agent/events.py", "13_capstone_events/agent_events.py"),
}

if len(sys.argv) != 2 or sys.argv[1] not in ANSWERS:
    print("Which chapter? For example:  python checks/catch_up.py 10")
    print("Chapters with an answer: " + ", ".join(ANSWERS))
    sys.exit(1)

chapter = sys.argv[1]
mine, answer = (COURSE / p for p in ANSWERS[chapter])
mine.parent.mkdir(exist_ok=True)
if mine.exists():
    kept = mine.with_name(mine.name + ".mine")
    shutil.copyfile(mine, kept)
    print(f"Kept your version as {kept.relative_to(COURSE)}")
shutil.copyfile(answer, mine)
print(f"Copied the working answer to {mine.relative_to(COURSE)}")
print(f"Now run:  python checks/check_ch{int(chapter):02d}.py")
