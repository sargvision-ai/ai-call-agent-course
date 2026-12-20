"""Chapter 15 capstone: a corporate event booking agent for Northstar Tech.

Northstar Tech needs a conference hall for 40 people, with lunch and a projector.
The agent finds venues, gives a quote, holds the venue, and confirms it.

    python 13_capstone_events/agent_events.py --demo
    python 13_capstone_events/agent_events.py
    python 13_capstone_events/agent_events.py --voice
"""
import json
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared import booking, config                         # noqa: E402
from shared.agent_loop import run_text_agent               # noqa: E402

with open(config.DATA_DIR / "events.json", encoding="utf-8") as f:
    EVENTS = json.load(f)
VENUES = {v["id"]: v for v in EVENTS["venues"]}


def holds_table():
    db = booking.connect()
    db.execute("""CREATE TABLE IF NOT EXISTS holds (
        hold_id TEXT PRIMARY KEY, venue_id TEXT NOT NULL, event_date TEXT NOT NULL,
        details TEXT NOT NULL, expires_at TEXT NOT NULL, status TEXT NOT NULL)""")
    return db


def _release_expired(db):
    """A hold that ran out frees the venue for other callers."""
    now = datetime.now().isoformat(timespec="seconds")
    expired = db.execute("SELECT hold_id FROM holds WHERE status = 'held' AND expires_at < ?",
                         [now]).fetchall()
    with db:
        for row in expired:
            db.execute("UPDATE holds SET status = 'expired' WHERE hold_id = ?", [row["hold_id"]])
            db.execute("DELETE FROM slots WHERE booking_id = ?", [row["hold_id"]])


def _check_date(day: str) -> str | None:
    try:
        when = date.fromisoformat(day)
    except ValueError:
        return "Please give the date as YYYY-MM-DD, for example 2027-01-22."
    if when < date.today():
        return "That date is in the past."
    return None


# ------------------------------------------------------------------ tools
def find_venues(date: str, headcount: int, needs: list | None = None) -> dict:
    error = _check_date(date)
    if error:
        return {"ok": False, "error": error}
    needs = [n.lower() for n in (needs or [])]
    db = holds_table()
    _release_expired(db)
    taken = {r["resource_id"] for r in db.execute("SELECT resource_id FROM slots WHERE slot = ?", [date])}
    db.close()
    fits = [v for v in EVENTS["venues"] if v["capacity"] >= int(headcount) and v["id"] not in taken]
    fits.sort(key=lambda v: v["capacity"])            # smallest room that fits comes first
    return {"ok": True, "date": date, "headcount": int(headcount), "needs": needs,
            "venues": [{"venue_id": v["id"], "name": v["name"], "area": v["area"],
                        "capacity": v["capacity"], "has_projector": v["has_projector"]} for v in fits]}


def quote(venue_id: str, date: str, headcount: int, extras: list | None = None) -> dict:
    venue = VENUES.get(venue_id)
    if venue is None:
        return {"ok": False, "error": f"No venue with id {venue_id}."}
    extras = [e.lower() for e in (extras or [])]
    lines = [("Hall for one day", venue["price_per_day"])]
    if "lunch" in extras:
        lines.append((f"Lunch for {headcount}", venue["lunch_per_person"] * int(headcount)))
    if not venue["has_projector"]:
        lines.append(("Projector (hired)", EVENTS["extras"]["projector"]["price"]))
    if "tea_breaks" in extras:
        lines.append((f"Tea breaks for {headcount}", EVENTS["extras"]["tea_breaks"]["price"] * int(headcount)))
    return {"ok": True, "venue_id": venue_id, "venue_name": venue["name"], "area": venue["area"],
            "date": date, "headcount": int(headcount), "extras": extras,
            "has_projector": venue["has_projector"], "lines": lines,
            "total": sum(amount for _, amount in lines),
            "tax_note": EVENTS["tax_rate_note"], "hold_hours": EVENTS["hold_hours"]}


def hold_booking(venue_id: str, date: str, headcount: int, company: str,
                 contact_name: str, phone_last4: str, extras: list | None = None) -> dict:
    phone_last4 = str(phone_last4)
    if not (len(phone_last4) == 4 and phone_last4.isdigit()):
        return {"ok": False, "error": "We only store the last 4 digits of the phone number."}
    error = _check_date(date)
    if error:
        return {"ok": False, "error": error}
    priced = quote(venue_id, date, headcount, extras)
    if not priced["ok"]:
        return priced
    db = holds_table()
    _release_expired(db)
    count = db.execute("SELECT COUNT(*) FROM holds").fetchone()[0]
    hold_id = f"EV-H{1001 + count}"
    expires = datetime.now() + timedelta(hours=EVENTS["hold_hours"])
    details = {"company": company, "contact_name": contact_name, "phone_last4": phone_last4,
               "headcount": int(headcount), "extras": priced["extras"], "total": priced["total"]}
    try:
        with db:
            db.execute("INSERT INTO slots VALUES (?,?,?)", [venue_id, date, hold_id])   # blocks the date
            db.execute("INSERT INTO holds VALUES (?,?,?,?,?, 'held')",
                       [hold_id, venue_id, date, json.dumps(details),
                        expires.isoformat(timespec="seconds")])
    except sqlite3.IntegrityError:
        db.close()
        return {"ok": False, "error": f"{VENUES[venue_id]['name']} was just taken on {date}."}
    db.close()
    return {"ok": True, "hold_id": hold_id, "venue_name": VENUES[venue_id]["name"],
            "date": date, "total": priced["total"],
            "expires_at": expires.strftime("%d %B, %I:%M %p")}


def confirm_booking(hold_id: str) -> dict:
    db = holds_table()
    _release_expired(db)
    row = db.execute("SELECT * FROM holds WHERE hold_id = ?", [hold_id]).fetchone()
    if row is None:
        db.close()
        return {"ok": False, "error": f"No hold with id {hold_id}."}
    booking_id = "EV-" + hold_id.split("-H")[1]
    if row["status"] == "confirmed":                   # asked twice: same answer
        db.close()
        return {"ok": True, "booking_id": booking_id, "already_confirmed": True}
    if row["status"] != "held":
        db.close()
        return {"ok": False, "error": "That hold has expired. Please search again."}
    with db:
        db.execute("UPDATE holds SET status = 'confirmed' WHERE hold_id = ?", [hold_id])
    db.close()
    return {"ok": True, "booking_id": booking_id, "venue_name": VENUES[row["venue_id"]]["name"],
            "date": row["event_date"]}


def _tool(name, description, properties, required):
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required}}}


TOOLS = [
    _tool("find_venues", "Find free venues for a date that fit the group.",
          {"date": {"type": "string", "description": "YYYY-MM-DD"},
           "headcount": {"type": "integer"},
           "needs": {"type": "array", "items": {"type": "string"},
                     "description": "For example projector, lunch"}},
          ["date", "headcount"]),
    _tool("quote", "Price a venue for the date, group size and extras. Always quote before holding.",
          {"venue_id": {"type": "string"}, "date": {"type": "string"},
           "headcount": {"type": "integer"},
           "extras": {"type": "array", "items": {"type": "string"},
                      "description": "lunch, tea_breaks"}},
          ["venue_id", "date", "headcount"]),
    _tool("hold_booking", "Hold a venue for 24 hours. Only after the caller agrees to the quote.",
          {"venue_id": {"type": "string"}, "date": {"type": "string"},
           "headcount": {"type": "integer"}, "company": {"type": "string"},
           "contact_name": {"type": "string"}, "phone_last4": {"type": "string"},
           "extras": {"type": "array", "items": {"type": "string"}}},
          ["venue_id", "date", "headcount", "company", "contact_name", "phone_last4"]),
    _tool("confirm_booking", "Confirm a held venue. Only after the caller says yes to confirm.",
          {"hold_id": {"type": "string"}}, ["hold_id"]),
]
HANDLERS = {"find_venues": find_venues, "quote": quote,
            "hold_booking": hold_booking, "confirm_booking": confirm_booking}

PROMPT = f"""You are the AI events assistant for a venue-booking desk in Bengaluru. Today is {date.today()}.
Say you are an AI if asked. Help company callers book a hall for a meeting or event.
Steps: ask date, headcount and needs -> find_venues -> quote the best fit -> ask for the
contact's name, last 4 phone digits and company -> read back venue, date, people and total, ask
"Shall I hold it?" -> hold_booking -> ask "Shall I confirm it now?" -> confirm_booking.
Quote only amounts the tools return, and say they are before GST. Never take payment details.
Keep each reply to two short sentences."""

GREETING = "Namaste, this is the AI events assistant. Which date and how many people is your event for?"

DEMO = [
    "Hello, I am calling from Northstar Tech. We need a conference hall on 22 January "
    "for 40 people with lunch and a projector.",
    "My name is Arjun Rao, last four digits 7302.",
    "Yes, please hold it.",
    "Yes, confirm it.",
    "Thank you, bye.",
]

if __name__ == "__main__":
    if "--voice" in sys.argv:
        from shared.voice import make_bot, start_voice_server
        bot = make_bot(PROMPT, GREETING, TOOLS, HANDLERS)
        start_voice_server()
    else:
        demo = "--demo" in sys.argv
        if demo:
            booking.reset_database()
        run_text_agent(PROMPT, GREETING, TOOLS, HANDLERS, DEMO if demo else None)
