"""The practice brain: a few hand-written rules that pretend to be an LLM.

It lets every chapter run with no internet and no cost, and it makes the
printed examples in the book repeatable. It is NOT intelligent. It only
understands sentences shaped like the demo conversations. Try typing
something unusual and watch it fail; that is exactly why we use a real
LLM in live mode.
"""
import json
import re
from datetime import date

from shared.say import rupees


def nice(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B')}"

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"], start=1)}
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
                "forty": 40, "thirty": 30, "fifty": 50, "sixty": 60}
YES = re.compile(r"\b(yes|yeah|haan|ha|ok|okay|sure|confirm|go ahead|book it)\b", re.I)
BYE = re.compile(r"\b(bye|goodbye|thank you|thanks|that's all)\b", re.I)


# ----------------------------------------------------- reading the caller
def _future_iso(day: int, month: int) -> str:
    today = date.today()
    year = today.year if (month, day) >= (today.month, today.day) else today.year + 1
    return date(year, month, day).isoformat()


def find_dates(text: str) -> list[str]:
    found = []
    for day, month in re.findall(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(" + "|".join(MONTHS) + r")", text, re.I):
        found.append(_future_iso(int(day), MONTHS[month.lower()]))
    # "12 to 14 January" -> both days in January
    short = re.search(r"\b(\d{1,2})\s*(?:to|-)\s*(\d{1,2})\s+(" + "|".join(MONTHS) + r")", text, re.I)
    if short and len(found) < 2:
        m = MONTHS[short.group(3).lower()]
        found = [_future_iso(int(short.group(1)), m), _future_iso(int(short.group(2)), m)]
    return found


def find_number(text: str, after_words: str) -> int | None:
    m = re.search(r"\b(\d+|" + "|".join(NUMBER_WORDS) + r")\s+(?:" + after_words + r")", text, re.I)
    if not m:
        return None
    word = m.group(1).lower()
    return int(word) if word.isdigit() else NUMBER_WORDS[word]


def find_name(text: str) -> str | None:
    m = re.search(r"(?i:my name is|this is|i am|i'm)\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)", text)
    return m.group(1) if m else None


def find_last4(text: str) -> str | None:
    m = re.search(r"(?<![-\d])\b(\d{4})\b(?!-)", text)
    return m.group(1) if m else None


# --------------------------------------------------- reading the history
def _user_texts(messages):
    return [m["content"] for m in messages if m["role"] == "user"]


def _tool_results(messages):
    """Pairs of (tool name, result dict) in the order they happened."""
    names = {}
    out = []
    for m in messages:
        if m["role"] == "assistant":
            for call in m.get("tool_calls", []):
                names[call["id"]] = call["function"]["name"]
        elif m["role"] == "tool":
            out.append((names.get(m["tool_call_id"], "?"), json.loads(m["content"])))
    return out


def _last_result(messages, name):
    for tool, result in reversed(_tool_results(messages)):
        if tool == name:
            return result
    return None


def _caller_details(messages):
    name = last4 = None
    for text in _user_texts(messages):
        name = find_name(text) or name
        last4 = find_last4(text) or last4
    return name, last4


def _call(tool, **arguments):
    return {"content": "", "tool_calls": [{"id": f"call_{tool}", "name": tool, "arguments": arguments}]}


def _say(text):
    return {"content": text, "tool_calls": []}


# ------------------------------------------------------------ the rules
def mock_reply(messages: list, tools: list | None) -> dict:
    tool_names = {t["function"]["name"] for t in (tools or [])}
    last = messages[-1]
    if last["role"] == "tool":
        return _after_tool(messages, tool_names)
    text = last["content"]

    if re.search(r"\bare you (a |an )?(real|human|person|robot|ai|bot|machine)", text, re.I):
        return _say("I am an AI assistant, not a person. I can book rooms, or connect you to the front desk.")
    if "transfer_to_human" in tool_names and re.search(
            r"\b(human|person|manager|real person|angry|useless|worst)\b", text, re.I):
        return _call("transfer_to_human", reason="Caller asked for a person")
    if re.search(r"\bcancel\b", text, re.I):
        m = re.search(r"\b([A-Z]{2}-\d{4})\b", text)
        if m and "cancel_booking" in tool_names:
            return _call("cancel_booking", booking_id=m.group(1))
        return _say("Sure. What is the booking id? It looks like HK-1001.")
    if BYE.search(text) and not YES.search(text):
        return _say("Thank you for calling. Goodbye.")

    if not tool_names:
        return _faq_rules(text)
    if "find_venues" in tool_names:
        return _events_rules(messages, text)
    if "check_pg_beds" in tool_names:
        return _pg_rules(messages, text)
    return _hotel_rules(messages, text, tool_names)


def _faq_rules(text):
    """Chapter 6 has no tools yet, so the practice brain answers from the hotel facts."""
    from shared.booking import HOTEL
    low = text.lower()
    if "check-in" in low or "check in" in low:
        return _say(f"Check-in is from {HOTEL['check_in_time']} and check-out is by "
                    f"{HOTEL['check_out_time']}.")
    for kind, info in HOTEL["room_types"].items():
        if kind in low:
            return _say(f"A {kind} room is {rupees(info['price_per_night'])} a night for up to "
                        f"{info['max_guests']} guests.")
    return _say("I do not have that information. I can ask the manager to call you back.")


def _hotel_rules(messages, text, tool_names):
    dates = find_dates(text)
    if len(dates) >= 2:
        room_type = next((t for t in ("standard", "deluxe", "family") if t in text.lower()), "")
        guests = find_number(text, "people|guests|persons|adults") or 1
        return _call("check_availability", date_from=dates[0], date_to=dates[1],
                     room_type=room_type, guests=guests)

    offer = _last_result(messages, "check_availability")
    name, last4 = _caller_details(messages)
    if "lookup_guest" in tool_names and name and last4 and _last_result(messages, "lookup_guest") is None:
        return _call("lookup_guest", name=name, phone_last4=last4)
    if offer and offer.get("available") and YES.search(text) and name and last4:
        room = offer["available"][0]
        return _call("book_room", name=name, phone_last4=last4, room_id=room["room_id"],
                     check_in=offer["date_from"], check_out=offer["date_to"])
    if offer and offer.get("available") and name and last4:
        room = offer["available"][0]
        return _say(f"Shall I book {room['type'].title()} Room {room['room_id']} from "
                    f"{nice(offer['date_from'])} to {nice(offer['date_to'])}, total {rupees(room['total'])}, "
                    f"for {name}? Please say yes or no.")
    if re.search(r"\b(do you have|is there|are there)\b", text, re.I):   # a question the data can't answer
        return _say("I don't know that, sorry. I can ask the front desk to call you back with the answer.")
    return _say("I can help you book a room. Which dates would you like, and for how many guests?")


def _pg_rules(messages, text):
    dates = find_dates(text)
    if dates:
        sharing = next((s for s in ("single", "double", "triple") if s in text.lower()), "")
        months = find_number(text, "months|month") or 1
        return _call("check_pg_beds", move_in=dates[0], sharing=sharing, months=months)
    offer = _last_result(messages, "check_pg_beds")
    name, last4 = _caller_details(messages)
    wants_food = any("food" in t.lower() and "no food" not in t.lower() for t in _user_texts(messages))
    if offer and offer.get("available") and YES.search(text) and name and last4:
        bed = offer["available"][0]
        return _call("book_pg_bed", name=name, phone_last4=last4, bed_id=bed["bed_id"],
                     move_in=offer["move_in"], months=offer["months"], food=wants_food)
    if offer and offer.get("available") and name and last4:
        bed = offer["available"][0]
        monthly = bed["rent_per_month"] + (offer["food_per_month"] if wants_food else 0)
        return _say(f"Shall I book bed {bed['bed_id']} from {nice(offer['move_in'])} for "
                    f"{offer['months']} months, {rupees(monthly)} a month"
                    f"{' with food' if wants_food else ''}, deposit {rupees(bed['rent_per_month'])}, "
                    f"for {name}? Please say yes or no.")
    return _say("I can help you find a bed. When do you want to move in?")


def _events_rules(messages, text):
    dates = find_dates(text)
    headcount = find_number(text, "people|guests|persons|employees")
    if dates and headcount:
        needs = [n for n in ("projector", "lunch") if n in text.lower()]
        return _call("find_venues", date=dates[0], headcount=headcount, needs=needs)
    venues = _last_result(messages, "find_venues")
    quote = _last_result(messages, "quote")
    hold = _last_result(messages, "hold_booking")
    name, last4 = _caller_details(messages)
    if hold and hold.get("ok") and YES.search(text):
        return _call("confirm_booking", hold_id=hold["hold_id"])
    if quote and quote.get("ok") and name and last4 and not YES.search(text):
        return _say(f"Shall I hold {quote['venue_name']} on {nice(quote['date'])} for {quote['headcount']} "
                    f"people, total {rupees(quote['total'])} before GST, for {name}? Please say yes or no.")
    if quote and quote.get("ok") and YES.search(text) and name and last4:
        company = re.search(r"from ([A-Z]\w+(?: \w+)*?)(?:[.,]| and|$)", " ".join(_user_texts(messages)))
        return _call("hold_booking", venue_id=quote["venue_id"], date=quote["date"],
                     headcount=quote["headcount"], company=company.group(1) if company else "Unknown",
                     contact_name=name, phone_last4=last4, extras=quote["extras"])
    if venues and venues.get("venues") and not quote:
        v = venues["venues"][0]
        extras = ["lunch"] if "lunch" in venues.get("needs", []) else []
        return _call("quote", venue_id=v["venue_id"], date=venues["date"],
                     headcount=venues["headcount"], extras=extras)
    return _say("I can help you book a venue. What date, and how many people?")


def _after_tool(messages, tool_names):
    tool, result = _tool_results(messages)[-1]
    if not result.get("ok", True):
        return _say(f"Sorry, {result['error']}")
    if tool == "check_availability":
        if not result["available"]:
            return _say("Sorry, no room of that kind is free on those dates. Shall I check other dates?")
        r = result["available"][0]
        return _say(f"{r['type'].title()} Room {r['room_id']} is free from {nice(result['date_from'])} "
                    f"to {nice(result['date_to'])}. It is {rupees(r['price_per_night'])} a night, "
                    f"{rupees(r['total'])} for {r['nights']} nights. May I have your name and "
                    f"the last four digits of your phone number?")
    if tool == "lookup_guest":
        if result.get("returning"):
            return _say(f"Welcome back, {result['name']}. Last time you stayed in a "
                        f"{result['last_room_type']} room. {_hotel_rules(messages, '', tool_names)['content']}")
        return _hotel_rules(messages, "", tool_names)
    if tool == "book_room":
        if result.get("already_booked"):
            return _say(f"That booking is already made: {result['booking_id']}. I did not make a second one.")
        return _say(f"Done. Your booking id is {result['booking_id']}. {result['payment']}")
    if tool == "cancel_booking":
        return _say(f"{result['message']} Booking id {result['booking_id']}.")
    if tool == "check_pg_beds":
        if not result["available"]:
            return _say("Sorry, no bed of that kind is free from that date.")
        b = result["available"][0]
        return _say(f"Bed {b['bed_id']} in {b['sharing']} sharing is free from {nice(result['move_in'])}. "
                    f"Rent is {rupees(b['rent_per_month'])} a month, food is "
                    f"{rupees(result['food_per_month'])} a month extra. {result['deposit_rule']} "
                    f"May I have your name and the last four digits of your phone number?")
    if tool == "book_pg_bed":
        if result.get("already_booked"):
            return _say(f"That bed is already booked for you: {result['booking_id']}.")
        return _say(f"Done. Your booking id is {result['booking_id']}. {result['payment']}")
    if tool == "find_venues":
        if not result["venues"]:
            return _say("Sorry, no venue fits that date and group size.")
        return _call("quote", venue_id=result["venues"][0]["venue_id"], date=result["date"],
                     headcount=result["headcount"],
                     extras=["lunch"] if "lunch" in result.get("needs", []) else [])
    if tool == "quote":
        return _say(f"{result['venue_name']} in {result['area']} fits {result['headcount']} people and "
                    f"{'has' if result['has_projector'] else 'can add'} a projector. The quote is "
                    f"{rupees(result['total'])} before GST. May I have your name, the last four digits "
                    f"of your phone, and your company name? Then I can hold it for {result['hold_hours']} hours.")
    if tool == "hold_booking":
        return _say(f"I have held {result['venue_name']} for you. Hold id {result['hold_id']}, valid until "
                    f"{result['expires_at']}. Shall I confirm it now?")
    if tool == "confirm_booking":
        return _say(f"Confirmed. Booking id {result['booking_id']}. The venue team will send the "
                    f"invoice to your office. Thank you.")
    if tool == "transfer_to_human":
        return _say("I am connecting you to a person at the front desk now. Please stay on the line.")
    return _say("Done.")
