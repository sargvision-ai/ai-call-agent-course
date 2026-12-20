"""Make text easy to say out loud (Chapter 7).

A voice model can misread "₹2,500" or "2027-01-12". We rewrite them first:
    "₹2,500"      -> "two thousand five hundred rupees"
    "2027-01-12"  -> "twelfth January"
    "₹1,25,000"   -> "one lakh twenty five thousand rupees"   (Indian system)
"""
import re
from datetime import date

ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
        "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
        "eighteen", "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
ORDINALS = {1: "first", 2: "second", 3: "third", 5: "fifth", 8: "eighth", 9: "ninth",
            12: "twelfth", 20: "twentieth", 30: "thirtieth"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def _below_100(n: int) -> str:
    if n < 20:
        return ONES[n]
    return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])


def _below_1000(n: int) -> str:
    if n < 100:
        return _below_100(n)
    rest = n % 100
    return ONES[n // 100] + " hundred" + ("" if rest == 0 else " " + _below_100(rest))


def number_to_words(n: int) -> str:
    """Indian system: thousand, lakh, crore."""
    if n == 0:
        return "zero"
    parts = []
    for size, name in [(10_000_000, "crore"), (100_000, "lakh"), (1000, "thousand")]:
        if n >= size:
            parts.append(number_to_words(n // size) + " " + name)
            n %= size
    if n:
        parts.append(_below_1000(n))
    return " ".join(parts)


def ordinal(n: int) -> str:
    if n in ORDINALS:
        return ORDINALS[n]
    if n > 20 and n % 10 and (n // 10) * 10 in (20, 30):
        return TENS[n // 10] + " " + ordinal(n % 10)
    word = number_to_words(n)
    return word[:-1] + "ieth" if word.endswith("y") else word + "th"


def date_to_words(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{ordinal(d.day)} {MONTHS[d.month - 1]}"


def speakable(text: str) -> str:
    """Rewrite rupee amounts and ISO dates so they are spoken correctly."""
    text = re.sub(r"₹\s?([\d,]+)",
                  lambda m: number_to_words(int(m.group(1).replace(",", ""))) + " rupees", text)
    text = re.sub(r"\b(\d{4}-\d{2}-\d{2})\b", lambda m: date_to_words(m.group(1)), text)
    return text


def rupees(amount: int) -> str:
    """Write money the Indian way for the screen: 125000 -> ₹1,25,000."""
    s = str(int(amount))
    if len(s) <= 3:
        return "₹" + s
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return "₹" + ",".join(groups + [tail])
