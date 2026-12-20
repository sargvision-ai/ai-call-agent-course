"""Chapter 6: brain. Chat with the Hotel Kanchan receptionist (text only).

    python 04_llm_chat/chat.py            (you type as the caller)
    python 04_llm_chat/chat.py --demo     (plays the sample conversation)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared import config                  # noqa: E402
from shared.agent_loop import run_text_agent   # noqa: E402
from shared.booking import HOTEL           # noqa: E402
from shared.say import rupees              # noqa: E402

price_list = "\n".join(
    f"- {kind}: {rupees(info['price_per_night'])} per night, up to {info['max_guests']} guests"
    for kind, info in HOTEL["room_types"].items()
)

# The system prompt is the agent's job description.
SYSTEM_PROMPT = f"""You are the phone receptionist for {HOTEL['name']}, a small hotel in {HOTEL['city']}.
You are an AI assistant. If anyone asks, say clearly that you are an AI.

Facts you may use (do not use any other prices or facts):
{price_list}
- Check-in from {HOTEL['check_in_time']}, check-out by {HOTEL['check_out_time']}.
- {HOTEL['payment_rule']}

Rules:
- Keep every reply to one or two short sentences. This is a phone call.
- If you do not know something, say so and offer a call back from the manager. Never guess.
- Never ask for card numbers, UPI PINs, Aadhaar or other ID numbers.
"""

GREETING = f"Namaste, this is the AI assistant for {HOTEL['name']}. How can I help you?"

DEMO = [
    "What time is check-in?",
    "How much is a deluxe room?",
    "Do you have a swimming pool?",
    "Thank you, bye.",
]

if __name__ == "__main__":
    if "--show-prompt" in sys.argv:
        print(SYSTEM_PROMPT)
    run_text_agent(SYSTEM_PROMPT, GREETING, tools=[], handlers={},
                   demo_lines=DEMO if "--demo" in sys.argv else None)
    if config.use_mock():
        print("(Practice mode used fixed answers. Add a key to talk to the real LLM.)")
