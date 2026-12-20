"""Done-when checks for Chapter 10: my_agent/booking.py"""
from datetime import date, timedelta

from _load import check, done, load

m = load("my_agent/booking.py", "shared/booking.py")
soon = date.today() + timedelta(days=30)
d1, d2, mid = soon.isoformat(), (soon + timedelta(days=2)).isoformat(), (soon + timedelta(days=1)).isoformat()
m.reset_database()
first = m.book_room("Riya Sharma", "4821", "104", d1, d2)
check("a booking works and costs 2 nights x ₹2,500 = ₹5,000", lambda: first["ok"] and first["total"] == 5000)
check("saying yes twice gives the SAME booking id (idempotency)",
      lambda: m.book_room("Riya Sharma", "4821", "104", d1, d2)["booking_id"] == first["booking_id"])
check("another caller can't take room 104 for an overlapping night",
      lambda: not m.book_room("Aman Gupta", "9034", "104", mid, d2)["ok"])
check("check_availability no longer lists room 104",
      lambda: "104" not in [r["room_id"] for r in m.check_availability(d1, d2, "deluxe", 2)["available"]])
check("a full phone number is refused (last 4 digits only)",
      lambda: not m.book_room("Test", "9876543210", "101", d1, d2)["ok"])
check("dates in the past are refused", lambda: not m.check_availability("2020-01-01", "2020-01-03")["ok"])
check("cancelling frees the room again",
      lambda: m.cancel_booking(first["booking_id"])["ok"] and m.book_room("Aman Gupta", "9034", "104", mid, d2)["ok"])
m.reset_database()
done("booking tools")
