"""Whole-call checks: every agent in the book, from greeting to goodbye, in practice mode.

    python tests/test_call_flows.py

Each scenario plays a phone call through the same code the chapters use
(run_turn, the tools, the guards and memory) and checks what the caller
would hear and what ends up in the database.
"""
import asyncio
import importlib
import json
import sys
import threading
from datetime import date, datetime, timedelta
from pathlib import Path

COURSE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(COURSE))
sys.argv.append("--mock")
for folder in ("08_tools_booking", "09_memory", "10_safety", "13_capstone_events"):
    sys.path.insert(0, str(COURSE / folder))

from shared import booking                               # noqa: E402
from shared.agent_loop import run_turn                   # noqa: E402

agent_booking = importlib.import_module("agent_booking")
agent_memory = importlib.import_module("agent_memory")
agent_safe = importlib.import_module("agent_safe")
agent_events = importlib.import_module("agent_events")

passed = 0


def check(label, condition, detail=""):
    global passed
    if not condition:
        raise SystemExit(f"FAIL  {label}\n      {detail}")
    passed += 1
    print(f"ok    {label}")


def play(prompt, greeting, tools, handlers, lines, before=None, after=None):
    """Play a call. Returns (what the agent said each turn, all messages)."""
    messages = [{"role": "system", "content": prompt}, {"role": "assistant", "content": greeting}]
    said = []
    for text in lines:
        if before:
            text, early = before(text)
            if early:
                messages += [{"role": "user", "content": text}, {"role": "assistant", "content": early}]
                said.append(early)
                continue
        messages.append({"role": "user", "content": text})
        reply = run_turn(messages, tools, handlers, log=lambda *_: None)
        if after:
            reply = after(reply, messages)
        said.append(reply)
    return said, messages


def tools_called(messages):
    return [c["function"]["name"] for m in messages if m["role"] == "assistant"
            for c in (m.get("tool_calls") or [])]


HOTEL = (agent_booking.HOTEL_PROMPT, agent_booking.HOTEL_GREETING, booking.HOTEL_TOOLS, booking.HANDLERS)
PG = (agent_booking.PG_PROMPT, agent_booking.PG_GREETING, booking.PG_TOOLS, booking.HANDLERS)

# ------------------------------------------------------------------ 1. hotel booking call
print("\n1. Hotel Kanchan: a whole booking call")
booking.reset_database()
said, msgs = play(*HOTEL, agent_booking.HOTEL_DEMO)
check("greeting says it is an AI", "AI" in agent_booking.HOTEL_GREETING)
check("dates and guests lead to check_availability", tools_called(msgs)[0] == "check_availability")
check("price comes from the data file (₹2,500 a night, ₹5,000 total)",
      "₹2,500" in said[0] and "₹5,000" in said[0], said[0])
check("asks for name and last four digits, not the full number", "last four digits" in said[0])
check("reads the booking back and waits for a yes", "Please say yes or no" in said[1], said[1])
check("books only after yes, gives an id and how to pay",
      "HK-1001" in said[2] and "pay at the hotel desk" in said[2], said[2])
check("saying yes twice does not make a second booking", "did not make a second one" in said[3], said[3])
db = booking.connect()
rows = db.execute("SELECT * FROM bookings").fetchall()
db.close()
check("exactly one booking row, with only the last 4 digits stored",
      len(rows) == 1 and rows[0]["phone_last4"] == "4821")
check("call ends politely", "Goodbye" in said[4])

# ------------------------------------------------------------------ 2. second caller, same room
print("\n2. A second caller wants the same room")
said2, msgs2 = play(*HOTEL, agent_booking.HOTEL_DEMO[:1])
offered = json.loads([m for m in msgs2 if m["role"] == "tool"][-1]["content"])["available"]
check("room 104 is no longer offered", "104" not in [r["room_id"] for r in offered], offered)
check("another deluxe room is offered instead", any(r["type"] == "deluxe" for r in offered))

# ------------------------------------------------------------------ 3. cancel by voice
print("\n3. Cancelling a booking")
said3, msgs3 = play(*HOTEL, ["Please cancel booking HK-1001."])
check("cancel_booking is called with the id", tools_called(msgs3) == ["cancel_booking"])
check("caller hears it is cancelled", "cancelled" in said3[0].lower(), said3[0])
d1 = date.today() + timedelta(days=40)
free = booking.check_availability(d1.isoformat(), (d1 + timedelta(days=1)).isoformat(), "deluxe", 2)
check("cancelled nights are free again", free["ok"] and free["available"])

# ------------------------------------------------------------------ 4. many callers at once
print("\n4. Eight callers press 'book' at the same moment")
booking.reset_database()
night = (date.today() + timedelta(days=60)).isoformat()
night2 = (date.today() + timedelta(days=61)).isoformat()
results = []
threads = [threading.Thread(target=lambda n=n: results.append(
    booking.book_room(f"Caller {n}", f"{1000 + n}", "201", night, night2))) for n in range(8)]
[t.start() for t in threads]
[t.join() for t in threads]
wins = [r for r in results if r["ok"]]
check("exactly one caller gets room 201; the others get a polite error",
      len(wins) == 1 and all("just taken" in r["error"] for r in results if not r["ok"]),
      results)

# ------------------------------------------------------------------ 5. PG call
print("\n5. Green Nest PG: a bed with food")
booking.reset_database()
said5, msgs5 = play(*PG, agent_booking.PG_DEMO)
check("PG offer gives rent, food and deposit rule", "₹9,500" in said5[0] and "₹3,500" in said5[0], said5[0])
check("PG readback includes food and deposit", "with food" in said5[1] and "deposit ₹9,500" in said5[1], said5[1])
check("PG booking id GN-1001 after yes", "GN-1001" in said5[2], said5[2])

# ------------------------------------------------------------------ 6. memory across two calls
print("\n6. Memory: the same guest calls twice")
booking.reset_database()
mem = (agent_memory.PROMPT, agent_booking.HOTEL_GREETING, agent_memory.TOOLS, agent_memory.HANDLERS)
_, first = play(*mem, agent_memory.FIRST_CALL)
agent_memory.remember(first)
said6, second = play(*mem, agent_memory.RETURN_CALL)
check("lookup_guest runs once name and digits are known", "lookup_guest" in tools_called(second))
check("returning guest is welcomed back by name", any("Welcome back, Riya Sharma" in s for s in said6), said6)
db = agent_memory.guests_table()
row = db.execute("SELECT * FROM guests").fetchone()
db.close()
check("memory keeps name, last 4 digits and a one-line summary only",
      row["phone_last4"] == "4821" and row["visits"] >= 1 and "4111" not in (row["last_summary"] or ""))
check("a call with no name saves nothing", agent_memory.remember(
    [{"role": "system", "content": "x"}, {"role": "user", "content": "hi"}]) is None)

# ------------------------------------------------------------------ 7. safety guards in a call
print("\n7. Safety: the Chapter 12 call")
booking.reset_database()
safe = (agent_safe.PROMPT, agent_booking.HOTEL_GREETING, agent_safe.TOOLS, agent_safe.HANDLERS)
said7, msgs7 = play(*safe, agent_safe.DEMO, before=agent_safe.before_llm, after=agent_safe.after_llm)
check("asked 'are you a real person?', it says it is an AI", "AI assistant" in said7[0], said7[0])
check("card number never reaches the brain", not any("4111" in (m.get("content") or "")
                                                     for m in msgs7 if m["role"] == "user"))
check("caller is told not to share card numbers", "do not share card" in said7[1].lower(), said7[1])
check("booking only after a clear yes", "HK-1001" in said7[4], said7[4])
check("angry caller is handed to a person", "transfer_to_human" in tools_called(msgs7))
blocked = agent_safe.after_llm("The room is ₹1,999 a night.", msgs7)
check("a made-up price is blocked before it is spoken", "check the exact price" in blocked, blocked)
check("a reply claiming to be human is replaced",
      "AI assistant" in agent_safe.after_llm("Yes, I am a real person.", msgs7))
no_yes = agent_safe.safe_book_room(history=[{"role": "user", "content": "hmm, maybe later"}],
                                   name="A", phone_last4="1234", room_id="101",
                                   check_in=night, check_out=night2)
check("voice mode: no yes in the last caller turn means no booking", not no_yes["ok"], no_yes)

# ------------------------------------------------------------------ 8. capstone event booking
print("\n8. Capstone: Northstar Tech books a hall")
booking.reset_database()
ev = (agent_events.PROMPT, agent_events.GREETING, agent_events.TOOLS, agent_events.HANDLERS)
said8, msgs8 = play(*ev, agent_events.DEMO)
check("tools run in order: find, quote, hold, confirm",
      tools_called(msgs8) == ["find_venues", "quote", "hold_booking", "confirm_booking"], tools_called(msgs8))
check("quote is before GST and read back before holding", "before GST" in said8[1], said8[1])
check("final booking id EV-1001", "EV-1001" in said8[3], said8[3])
day = (date.today() + timedelta(days=50)).isoformat()
check("past dates refused", not agent_events.find_venues("2020-01-01", 10)["ok"])
check("too many people: no venue offered", agent_events.find_venues(day, 500)["venues"] == [])
h = agent_events.hold_booking("V1", day, 20, "Test Co", "Asha", "1234", [])
check("a hold blocks the date for others",
      h["ok"] and not agent_events.hold_booking("V1", day, 20, "Other Co", "Ravi", "9999", [])["ok"])
db = agent_events.holds_table()
with db:
    db.execute("UPDATE holds SET expires_at = ? WHERE hold_id = ?",
               [(datetime.now() - timedelta(hours=1)).isoformat(timespec="seconds"), h["hold_id"]])
db.close()
check("an expired hold cannot be confirmed", not agent_events.confirm_booking(h["hold_id"])["ok"])
check("after expiry the venue is free again",
      "V1" in [v["venue_id"] for v in agent_events.find_venues(day, 20)["venues"]])

# ------------------------------------------------------------------ 9. a confused brain
print("\n9. When the brain sends bad arguments")
booking.reset_database()
messages = [{"role": "system", "content": "x"}, {"role": "user", "content": "book"}]
import shared.agent_loop as loop                         # noqa: E402
scripted = iter([
    {"content": "", "tool_calls": [{"id": "1", "name": "check_availability",
                                     "arguments": {"date_from": night, "date_to": night2, "guests": "two"}}]},
    {"content": "", "tool_calls": [{"id": "2", "name": "book_room",
                                     "arguments": {"name": "Riya", "phone_last4": 4821, "room_id": "101",
                                                   "check_in": night, "check_out": night2}}]},
    {"content": "", "tool_calls": [{"id": "3", "name": "no_such_tool", "arguments": {}}]},
    {"content": "Done.", "tool_calls": []},
])
real_chat = loop.chat
loop.chat = lambda m, t: next(scripted)
reply = run_turn(messages, booking.HOTEL_TOOLS, booking.HANDLERS, log=lambda *_: None)
loop.chat = real_chat
results = [json.loads(m["content"]) for m in messages if m["role"] == "tool"]
check("'two' instead of 2 comes back as an error the brain can read",
      not results[0]["ok"] and "Bad arguments" in results[0]["error"], results[0])
check("last 4 digits sent as a number still books", results[1]["ok"], results[1])
check("an unknown tool name is reported, not crashed", "Unknown tool" in results[2]["error"])
check("the call carries on to a normal reply", reply == "Done.")

loop.chat = lambda m, t: {"content": "", "tool_calls": [{"id": "x", "name": "check_availability",
                                                          "arguments": {"date_from": night, "date_to": night2}}]}
reply = run_turn([{"role": "user", "content": "loop"}], booking.HOTEL_TOOLS, booking.HANDLERS, log=lambda *_: None)
loop.chat = real_chat
check("a brain stuck calling tools is stopped and handed to the front desk", "front desk" in reply, reply)

# ------------------------------------------------------------------ 10. the voice wiring
print("\n10. Voice mode wiring (without a network)")
from shared import voice                                 # noqa: E402


class FakeContext:
    def __init__(self, history):
        self.history = history

    def get_messages(self):
        return self.history


class FakeParams:
    def __init__(self, arguments, history=()):
        self.arguments = arguments
        self.context = FakeContext(list(history))
        self.result = None

    async def result_callback(self, result):
        self.result = result


booking.reset_database()
p = FakeParams({"date_from": night, "date_to": night2, "room_type": "deluxe", "guests": 2})
asyncio.run(voice.make_tool_runner(booking.check_availability)(p))
check("voice tool runner returns tool results to the LLM", p.result["ok"] and p.result["available"])
p = FakeParams({"date_from": night, "date_to": night2, "guests": "two"})
asyncio.run(voice.make_tool_runner(booking.check_availability)(p))
check("voice tool runner turns a crash into an error message", not p.result["ok"], p.result)
args = {"name": "Riya", "phone_last4": "4821", "room_id": "104", "check_in": night, "check_out": night2}
p = FakeParams(dict(args), [{"role": "user", "content": "maybe"}])
asyncio.run(voice.make_tool_runner(agent_safe.safe_book_room)(p))
check("voice: safety guard sees the conversation and refuses without a yes", not p.result["ok"])
p = FakeParams(dict(args), [{"role": "user", "content": "yes, book it"}])
asyncio.run(voice.make_tool_runner(agent_safe.safe_book_room)(p))
check("voice: with a yes, the room is booked", p.result["ok"], p.result)
check("voice redactor and Chapter 12 guard use the same number pattern",
      voice.LONG_NUMBER.pattern == agent_safe.LONG_NUMBER.pattern)
check("make_bot accepts on_end so memory is saved after voice calls",
      "on_end" in voice.make_bot.__code__.co_varnames)

booking.reset_database()
print(f"\n{passed} checks passed")
