"""Checks for the rules the book promises. Run: python tests/test_rules.py"""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.argv.append("--mock")
from shared import booking                       # noqa: E402
from shared.say import number_to_words, rupees, speakable   # noqa: E402

passed = 0


def check(label, condition):
    global passed
    if not condition:
        raise SystemExit(f"FAIL  {label}")
    passed += 1
    print(f"ok    {label}")


soon = date.today() + timedelta(days=30)
d1, d2, d3 = soon.isoformat(), (soon + timedelta(days=2)).isoformat(), (soon + timedelta(days=1)).isoformat()

booking.reset_database()
a = booking.book_room("Riya Sharma", "4821", "104", d1, d2)
check("first booking succeeds", a["ok"] and a["booking_id"] == "HK-1001" and a["total"] == 5000)
b = booking.book_room("Riya Sharma", "4821", "104", d1, d2)
check("same request twice returns the same booking (idempotent)", b.get("already_booked") and b["booking_id"] == "HK-1001")
c = booking.book_room("Aman Gupta", "9034", "104", d3, d2)
check("overlapping night for another caller is refused (UNIQUE slot)", not c["ok"])
free = booking.check_availability(d1, d2, "deluxe", 2)["available"]
check("room 104 no longer shows as free", "104" not in [r["room_id"] for r in free])
check("cancel works", booking.cancel_booking("HK-1001")["ok"])
check("cancelled room is free again", booking.book_room("Aman Gupta", "9034", "104", d3, d2)["ok"])
check("full phone number is refused", not booking.book_room("X", "9876543210", "101", d1, d2)["ok"])
check("past dates are refused", not booking.check_availability("2020-01-01", "2020-01-02")["ok"])
check("more than 14 nights is refused",
      not booking.check_availability(d1, (soon + timedelta(days=20)).isoformat())["ok"])
check("too many guests finds no standard room",
      booking.check_availability(d1, d2, "standard", 3)["available"] == [])
pg = booking.book_pg_bed("Kabir Das", "5567", "D1-A", d1, 3, True)
check("PG: deposit is one month of rent, monthly includes food",
      pg["ok"] and pg["deposit"] == 9500 and pg["monthly_payment"] == 13000)
check("PG: same bed, same months refused for another person",
      not booking.book_pg_bed("Meera", "1111", "D1-A", d1, 1, False)["ok"])

check("2500 -> two thousand five hundred", number_to_words(2500) == "two thousand five hundred")
check("125000 -> one lakh twenty five thousand", number_to_words(125000) == "one lakh twenty five thousand")
check("rupees(125000) -> ₹1,25,000", rupees(125000) == "₹1,25,000")
check("speakable rewrites rupees and dates",
      speakable("₹2,500 on 2027-01-12") == "two thousand five hundred rupees on twelfth January")
booking.reset_database()
print(f"\n{passed} checks passed")
