"""Done-when checks for Chapter 15: my_agent/events.py"""
from datetime import date, timedelta

from _load import check, done, load

m = load("my_agent/events.py", "13_capstone_events/agent_events.py")
day = (date.today() + timedelta(days=40)).isoformat()
if hasattr(m, "reset_database"):
    m.reset_database()
else:
    from shared import booking
    booking.reset_database()
v = m.find_venues(day, 40, ["projector", "lunch"])
check("for 40 people the smallest fitting venue (V4, 45 seats) comes first", lambda: v["venues"][0]["venue_id"] == "V4")
q = m.quote("V4", day, 40, ["lunch"])
check("quote: ₹39,000 hall + 40 x ₹700 lunch = ₹67,000", lambda: q["total"] == 67000)
check("quote for a hall without a projector adds the ₹3,000 projector", lambda: m.quote("V3", day, 40, [])["total"] == 55000)
h = m.hold_booking("V4", day, 40, "Northstar Tech", "Arjun Rao", "7302", ["lunch"])
check("hold works", lambda: h["ok"])
check("a second company can't hold the same venue on the same day",
      lambda: not m.hold_booking("V4", day, 30, "Other Co", "Sam", "1111")["ok"])
c = m.confirm_booking(h["hold_id"])
check("confirm works, and confirming twice gives the same booking id",
      lambda: c["ok"] and m.confirm_booking(h["hold_id"])["booking_id"] == c["booking_id"])
check("a past date is refused", lambda: not m.find_venues("2020-01-01", 10)["ok"])
check("120 people: no venue fits", lambda: m.find_venues(day, 120)["venues"] == [])
done("event booking agent")
