"""Answer key for Chapter 12's prompt card: two small safety guards."""
import re

LONG_NUMBER = re.compile(r"(?:\d[ -]?){12,19}")          # card (13-19 digits) or Aadhaar (12)
HUMAN_CLAIM = re.compile(r"\bI am (a )?(human|real person|not an AI)\b", re.I)


def remove_secret_numbers(text: str) -> str:
    """Replace card or ID numbers with [number removed]."""
    return LONG_NUMBER.sub("[number removed]", text).rstrip() if LONG_NUMBER.search(text) else text


def reply_is_safe(reply: str, allowed_amounts: set[int]) -> bool:
    """True only if every rupee amount is allowed and the reply never claims to be human."""
    for amount in re.findall(r"₹([\d,]+)", reply):
        if int(amount.replace(",", "").rstrip(",")) not in allowed_amounts:
            return False
    return not HUMAN_CLAIM.search(reply)
