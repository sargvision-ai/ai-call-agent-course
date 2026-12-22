"""Chapter 10: hands. The agent checks and books real rooms in a database.

    python 08_tools_booking/agent_booking.py            (chat in the terminal)
    python 08_tools_booking/agent_booking.py --demo     (the book's sample call)
    python 08_tools_booking/agent_booking.py --pg --demo  (Green Nest PG version)
    python 08_tools_booking/agent_booking.py --voice    (talk in the browser; needs a key)
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared import booking                                  # noqa: E402
from shared.agent_loop import run_text_agent               # noqa: E402

TODAY = date.today().isoformat()

HOTEL_PROMPT = f"""# Role
You are the AI phone receptionist for Hotel Kanchan in Siliguri. Today is {TODAY}.

# Facts
Room prices and free rooms come only from the check_availability tool.
Payment: {booking.HOTEL['payment_rule']}

# Steps
1. Ask for the dates and number of guests. Convert dates to YYYY-MM-DD.
2. Call check_availability. Only quote prices that the tool returns.
3. Ask for the caller's name and the LAST FOUR digits of their phone number. Never the full number.
4. Read back the exact room, dates, guests and total, and ask "Shall I book it?"
5. Only after the caller says yes, call book_room. Then give the booking id.

# Style
One or two short, polite sentences. This is a phone call.

# Rules
- Say you are an AI if asked.
- Never ask for card, UPI or ID numbers."""

HOTEL_GREETING = ("Namaste, this is the AI assistant for Hotel Kanchan in Siliguri. "
                  "I am an AI, not a person. How can I help?")

PG_PROMPT = f"""# Role
You are the AI phone assistant for Green Nest PG in Bengaluru. Today is {TODAY}.

# Facts
Rent and free beds come only from the check_pg_beds tool. Food is optional and costs extra.
Deposit: {booking.PG['deposit_rule']['text']}

# Steps
1. Call check_pg_beds before quoting any rent.
2. Ask for the caller's name and the last four phone digits only.
3. Read back bed, move-in date, months, food, monthly total and deposit, and ask for a yes.
4. Only after a yes, call book_pg_bed.

# Style
Short, polite replies. This is a phone call.

# Rules
- Say you are an AI if asked.
- Never take payment details on the phone."""

PG_GREETING = "Namaste, this is the AI assistant for Green Nest PG. How can I help?"

HOTEL_DEMO = [
    "I need a deluxe room from 12 January to 14 January for two people.",
    "My name is Riya Sharma, last four digits 4821.",
    "Yes, please book it.",
    "Yes, book it.",                        # said twice: idempotency stops a second booking
    "Thank you, bye.",
]
PG_DEMO = [
    "I need a double sharing bed from 1 February for 3 months, with food.",
    "My name is Kabir Das, last four digits 5567.",
    "Yes, book it.",
    "Thank you, bye.",
]


def show_double_booking_guard(messages):
    """After the demo call: a second caller tries to take the same room."""
    first = next(m for m in messages if m["role"] == "tool" and '"booking_id"' in m["content"])
    import json
    made = json.loads(first["content"])
    print("\nA second caller now asks for the same room and dates:")
    result = booking.book_room("Aman Gupta", "9034", made["room_id"], made["check_in"], made["check_out"])
    print("   ", result)


if __name__ == "__main__":
    pg = "--pg" in sys.argv
    if "--voice" in sys.argv:
        from shared.voice import make_bot, start_voice_server
        if pg:
            bot = make_bot(PG_PROMPT, PG_GREETING, booking.PG_TOOLS, booking.HANDLERS)
        else:
            bot = make_bot(HOTEL_PROMPT, HOTEL_GREETING, booking.HOTEL_TOOLS, booking.HANDLERS)
        start_voice_server()
    else:
        demo = "--demo" in sys.argv
        if demo:
            booking.reset_database()
        if pg:
            run_text_agent(PG_PROMPT, PG_GREETING, booking.PG_TOOLS, booking.HANDLERS,
                           demo_lines=PG_DEMO if demo else None)
        else:
            messages = run_text_agent(HOTEL_PROMPT, HOTEL_GREETING, booking.HOTEL_TOOLS,
                                      booking.HANDLERS, demo_lines=HOTEL_DEMO if demo else None)
            if demo:
                show_double_booking_guard(messages)
