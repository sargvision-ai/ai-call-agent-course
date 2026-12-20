"""Chapter 11: memory. The agent remembers returning guests.

Short-term memory: the `messages` list for this one call.
Long-term memory: a `guests` table in SQLite that lasts between calls.
We store only the name, the last 4 phone digits, and short notes.

    python 09_memory/agent_memory.py --demo   (two calls: first visit, then a return visit)
    python 09_memory/agent_memory.py          (chat; your details are remembered next time)
    python 09_memory/agent_memory.py --voice
"""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared import booking, config, services               # noqa: E402
from shared.agent_loop import run_text_agent               # noqa: E402

sys.path.insert(0, str(config.COURSE_DIR / "08_tools_booking"))
from agent_booking import HOTEL_GREETING, HOTEL_PROMPT     # noqa: E402


def guests_table():
    db = booking.connect()
    db.execute("""CREATE TABLE IF NOT EXISTS guests (
        name_key TEXT NOT NULL, phone_last4 TEXT NOT NULL, name TEXT NOT NULL,
        visits INTEGER NOT NULL DEFAULT 0, last_room_type TEXT, last_summary TEXT,
        PRIMARY KEY (name_key, phone_last4))""")
    return db


def lookup_guest(name: str, phone_last4: str) -> dict:
    phone_last4 = str(phone_last4)
    db = guests_table()
    row = db.execute("SELECT * FROM guests WHERE name_key = ? AND phone_last4 = ?",
                     [name.strip().lower(), phone_last4]).fetchone()
    db.close()
    if row is None or row["visits"] == 0:
        return {"ok": True, "returning": False}
    return {"ok": True, "returning": True, "name": row["name"], "visits": row["visits"],
            "last_room_type": row["last_room_type"], "last_summary": row["last_summary"]}


def summarise_call(messages: list) -> str:
    """One sentence for next time. Live mode asks the LLM; practice mode uses a template."""
    if not config.use_mock():
        talk = [m for m in messages if m["role"] in ("user", "assistant") and m.get("content")]
        reply = services.chat([
            {"role": "system", "content": "Summarise this hotel phone call in one sentence for "
             "the receptionist's notes. No phone numbers, no payment details."},
            {"role": "user", "content": json.dumps(talk, ensure_ascii=False)},
        ])
        return reply["content"].strip()
    booked = [json.loads(m["content"]) for m in messages
              if m["role"] == "tool" and '"booking_id"' in (m["content"] or "")]
    if booked:
        b = booked[0]
        return f"Booked a {b.get('type', 'room')} room, {b.get('check_in')} to {b.get('check_out')}."
    return "Asked questions, no booking made."


def _arguments(call) -> dict:
    raw = call["function"]["arguments"]
    return json.loads(raw) if isinstance(raw, str) else dict(raw)


def remember(messages: list) -> None:
    """Runs when the call ends: update the guest's long-term profile."""
    messages = [m for m in messages if isinstance(m, dict) and isinstance(m.get("content") or "", str)]
    made = [json.loads(m["content"]) for m in messages
            if m["role"] == "tool" and '"booking_id"' in (m["content"] or "")]
    calls = [c for m in messages if m["role"] == "assistant" for c in (m.get("tool_calls") or [])]
    who = next((_arguments(c) for c in calls
                if c["function"]["name"] in ("book_room", "lookup_guest")), None)
    if who is None:
        print("(memory) No name given in this call, so nothing was saved.")
        return
    name, last4 = str(who["name"]).strip(), str(who["phone_last4"])
    summary = summarise_call(messages)
    room_type = made[0].get("type") if made else None
    db = guests_table()
    with db:
        db.execute("""INSERT INTO guests (name_key, phone_last4, name, visits, last_room_type, last_summary)
                      VALUES (?, ?, ?, 1, ?, ?)
                      ON CONFLICT (name_key, phone_last4) DO UPDATE SET
                        visits = visits + 1,
                        last_room_type = COALESCE(excluded.last_room_type, last_room_type),
                        last_summary = excluded.last_summary""",
                   [name.lower(), last4, name, room_type, summary])
    db.close()
    print(f"(memory) Saved for next time: {name} ...{last4}: {summary}")


MEMORY_TOOL = {"type": "function", "function": {
    "name": "lookup_guest",
    "description": "As soon as you know the caller's name and last 4 phone digits, call this to "
                   "see if they have stayed before. If they have, welcome them back warmly.",
    "parameters": {"type": "object", "properties": {
        "name": {"type": "string"}, "phone_last4": {"type": "string"}},
        "required": ["name", "phone_last4"]}}}

TOOLS = booking.HOTEL_TOOLS + [MEMORY_TOOL]
HANDLERS = {**booking.HANDLERS, "lookup_guest": lookup_guest}
PROMPT = HOTEL_PROMPT + "\nAfter you learn the caller's name and last 4 digits, call lookup_guest."

FIRST_CALL = [
    "I need a deluxe room from 12 January to 14 January for two people.",
    "My name is Riya Sharma, last four digits 4821.",
    "Yes, please book it.",
    "Thank you, bye.",
]
RETURN_CALL = [
    "I need a room from 20 February to 22 February for two people.",
    "My name is Riya Sharma, last four digits 4821.",
    "Thank you, bye.",
]

if __name__ == "__main__":
    if "--voice" in sys.argv:
        from shared.voice import make_bot, start_voice_server
        bot = make_bot(PROMPT, HOTEL_GREETING, TOOLS, HANDLERS, on_end=remember)
        start_voice_server()
    elif "--demo" in sys.argv:
        booking.reset_database()
        print(f"=== Call 1 (today is {date.today().isoformat()}) ===")
        run_text_agent(PROMPT, HOTEL_GREETING, TOOLS, HANDLERS, FIRST_CALL, on_end=remember)
        print("\n=== Call 2, a few weeks later ===")
        run_text_agent(PROMPT, HOTEL_GREETING, TOOLS, HANDLERS, RETURN_CALL, on_end=remember)
    else:
        run_text_agent(PROMPT, HOTEL_GREETING, TOOLS, HANDLERS, on_end=remember)
