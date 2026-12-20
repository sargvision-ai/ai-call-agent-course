"""The text version of an agent: type as the caller, read the agent's replies.

Every agent chapter (10 to 15) can run in two ways:
    python agent_booking.py            -> chat in the terminal (this file)
    python agent_booking.py --voice    -> talk in the browser (shared/voice.py)
    python agent_booking.py --demo     -> play the book's sample conversation
"""
import json

from shared import config
from shared.services import assistant_message, chat

MAX_TOOL_ROUNDS = 5


def short(value, limit: int = 88) -> str:
    """Shorten long tool data so each log line fits on one line."""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return text if len(text) <= limit else text[: limit - 3] + "..."


def run_turn(messages: list, tools: list, handlers: dict, log=print) -> str:
    """Let the brain answer one caller turn, running any tools it asks for."""
    for _ in range(MAX_TOOL_ROUNDS):
        reply = chat(messages, tools)
        messages.append(assistant_message(reply))
        if not reply["tool_calls"]:
            return reply["content"]
        for call in reply["tool_calls"]:
            handler = handlers.get(call["name"])
            if handler is None:
                result = {"ok": False, "error": f"Unknown tool {call['name']}"}
            else:
                try:
                    result = handler(**call["arguments"])
                except (TypeError, ValueError) as error:   # the brain sent wrong arguments
                    result = {"ok": False, "error": f"Bad arguments: {error}"}
            log(f"    [tool] {short(call['name'] + json.dumps(call['arguments'], ensure_ascii=False), 88)}")
            log(f"        -> {short(result, 88)}")
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": json.dumps(result, ensure_ascii=False)})
    return "Sorry, I am having trouble. Let me connect you to the front desk."


def run_text_agent(system_prompt: str, greeting: str, tools: list, handlers: dict,
                   demo_lines: list[str] | None = None, before_llm=None, after_llm=None,
                   on_end=None) -> list:
    """Run a conversation in the terminal.

    before_llm(text) and after_llm(reply, messages) are optional safety
    checks used in Chapter 12. on_end(messages) runs when the call ends.
    """
    print(config.mode_banner())
    messages = [{"role": "system", "content": system_prompt},
                {"role": "assistant", "content": greeting}]
    print(f"Agent:  {greeting}")
    lines = iter(demo_lines) if demo_lines else None
    while True:
        if lines is not None:
            text = next(lines, None)
            if text is None:
                break
            print(f"Caller: {text}")
        else:
            try:
                text = input("Caller: ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if text.lower() in {"quit", "exit", ""}:
                break
        if before_llm:
            text, early_reply = before_llm(text)
            if early_reply:
                messages += [{"role": "user", "content": text},
                             {"role": "assistant", "content": early_reply}]
                print(f"Agent:  {early_reply}")
                continue
        messages.append({"role": "user", "content": text})
        answer = run_turn(messages, tools, handlers)
        if after_llm:
            answer = after_llm(answer, messages)
            messages[-1]["content"] = answer
        print(f"Agent:  {answer}")
        if answer.endswith("Goodbye."):
            break
    if on_end:
        on_end(messages)
    return messages
