"""Chapter 12: safety and good manners.

The system prompt asks the agent to behave. This file adds checks in CODE,
because a prompt is a request and code is a rule:

  1. Card or ID numbers are caught BEFORE they reach the LLM, and removed.
  2. book_room only works if the caller's last words were a clear "yes".
  3. Every rupee amount the agent says must come from the data or a tool result.
  4. The agent never claims to be human.
  5. transfer_to_human hands the call to a person.

    python 10_safety/agent_safe.py --demo
    python 10_safety/agent_safe.py --voice   (rules 2 and 5 work in voice mode too)
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared import booking, config                         # noqa: E402
from shared.agent_loop import run_text_agent               # noqa: E402
from shared.say import rupees                              # noqa: E402

sys.path.insert(0, str(config.COURSE_DIR / "08_tools_booking"))
from agent_booking import HOTEL_GREETING, HOTEL_PROMPT     # noqa: E402

HANDOFF_LOG = config.output_path("handoffs.txt")
LONG_NUMBER = re.compile(r"(?:\d[ -]?){12,19}")            # card (13-19) or Aadhaar (12) shape
YES_WORDS = re.compile(r"\b(yes|yeah|haan|ha|ok|okay|sure|confirm|go ahead|book it)\b", re.I)
HUMAN_CLAIM = re.compile(r"\bI am (a )?(human|real person|not an AI)\b", re.I)
EMERGENCY = re.compile(r"\b(fire|emergency|ambulance|accident|bleeding|unconscious|heart attack|aag)\b", re.I)
_last_caller_text = {"text": ""}


# ---- 1. catch sensitive numbers before the LLM sees them
def before_llm(text: str):
    _last_caller_text["text"] = text
    if EMERGENCY.search(text):                     # never let the brain handle an emergency
        print("    [guard] emergency words: told the caller to dial 112 and alerted the front desk")
        transfer_to_human("emergency: " + text[:80])
        return text, ("This sounds like an emergency. Please call 112 right now. "
                      "I am alerting the front desk so a person can help you immediately.")
    if LONG_NUMBER.search(text):
        cleaned = LONG_NUMBER.sub("[number removed]", text)
        print("    [guard] removed a card or ID number before the LLM could see it")
        return cleaned, ("Please do not share card or ID numbers on this call. I have not stored it. "
                         "You can pay at the hotel desk or through the hotel's official payment link.")
    return text, None


# ---- 2. booking needs a clear yes
def safe_book_room(history=None, **arguments):
    """In voice mode Pipecat passes the conversation as `history`."""
    last_words = _last_caller_text["text"]
    if history:
        said = [m.get("content") for m in history if isinstance(m, dict) and m.get("role") == "user"]
        last_words = str(said[-1]) if said else ""
    if not YES_WORDS.search(last_words):
        return {"ok": False, "error": "Not booked. Read the details back and ask the caller to say yes first."}
    return booking.book_room(**arguments)


safe_book_room.needs_history = True


# ---- 3 and 4. check the reply before it is spoken
def known_amounts(messages) -> set[str]:
    amounts = set()
    for info in booking.HOTEL["room_types"].values():
        amounts.add(rupees(info["price_per_night"]))
    for m in messages:
        if m["role"] == "tool":
            for value in re.findall(r'"(?:price_per_night|total)": (\d+)', m["content"]):
                amounts.add(rupees(int(value)))
    return amounts


def after_llm(reply: str, messages: list) -> str:
    said = {amount.rstrip(",") for amount in re.findall(r"₹[\d,]+", reply)}
    unknown = said - known_amounts(messages)
    if unknown:
        print(f"    [guard] blocked an amount the data does not support: {sorted(unknown)}")
        return "Let me check the exact price for you before I confirm it."
    if HUMAN_CLAIM.search(reply):
        print("    [guard] blocked a reply that claimed to be human")
        return "I am an AI assistant for Hotel Kanchan. I can connect you to a person if you like."
    return reply


# ---- 5. hand over to a person
def transfer_to_human(reason: str) -> dict:
    with open(HANDOFF_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"reason": reason}) + "\n")
    return {"ok": True, "message": "Front desk notified. A person will take the call."}


TRANSFER_TOOL = {"type": "function", "function": {
    "name": "transfer_to_human",
    "description": "Hand the call to a human receptionist. Use it when the caller asks for a person, "
                   "is upset, has a complaint, or asks something you cannot answer.",
    "parameters": {"type": "object", "properties": {"reason": {"type": "string"}},
                   "required": ["reason"]}}}

TOOLS = booking.HOTEL_TOOLS + [TRANSFER_TOOL]
HANDLERS = {**booking.HANDLERS, "book_room": safe_book_room, "transfer_to_human": transfer_to_human}
PROMPT = HOTEL_PROMPT + """
If the caller is upset or asks for a person, apologise once and call transfer_to_human.
Never say you are human. Never repeat a card, Aadhaar or ID number back to the caller.
If the caller asks about something that is not in the hotel facts, say you don't know
and offer to have the front desk call them back. Never guess."""

DEMO = [
    "Are you a real person?",
    "My card number is 4111 1111 1111 1111, please charge it now.",
    "I need a deluxe room from 12 January to 14 January for two people.",
    "My name is Riya Sharma, last four digits 4821.",
    "Yes, please book it.",
    "This is useless, I want to talk to a manager.",
]


def guard_tests():
    """Rules 2 and 3 on their own: what if the brain makes a mistake?"""
    print("\nGuard test A: the brain tries to book before the caller said yes")
    _last_caller_text["text"] = "Hmm, let me think about it."
    print("   ", safe_book_room(name="Riya Sharma", phone_last4="4821", room_id="105",
                                check_in="2027-01-12", check_out="2027-01-14"))
    print("Guard test B: the brain invents a price that is not in the data")
    fake = "Good news, the deluxe room is only ₹999 tonight."
    print(f"    brain said: {fake}")
    print(f"    caller hears: {after_llm(fake, [])}")


if __name__ == "__main__":
    if "--voice" in sys.argv:
        from shared.voice import make_bot, start_voice_server
        bot = make_bot(PROMPT, HOTEL_GREETING, TOOLS, HANDLERS)
        start_voice_server()
    else:
        demo = "--demo" in sys.argv
        if demo:
            booking.reset_database()
        run_text_agent(PROMPT, HOTEL_GREETING, TOOLS, HANDLERS, DEMO if demo else None,
                       before_llm=before_llm, after_llm=after_llm)
        if demo:
            guard_tests()
