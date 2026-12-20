"""The agent's hands: tools that check and book rooms and PG beds.

The rooms and prices come only from data/rooms.json. The agent must never
make up a price; it reads it from what these tools return.

Bookings live in data/bookings.sqlite. Two rules keep them safe:

1. No double booking. Each room-night (or bed-month) is one row in the
   `slots` table, and the table says (resource_id, slot) must be UNIQUE.
   If two callers try to take Room 104 on 12 January, the database
   accepts the first and refuses the second.

2. Idempotency ("asking twice gives the same result"). Every booking has a
   request_key made from who, what and when. If the same request arrives
   twice (the caller repeats "yes", or the network sends it again), we
   return the booking we already made instead of making a second one.
"""
import json
import sqlite3
from datetime import date, datetime, timedelta

from shared import config

DB_PATH = config.DATA_DIR / "bookings.sqlite"
MAX_NIGHTS = 14


def load_data() -> dict:
    with open(config.DATA_DIR / "rooms.json", encoding="utf-8") as f:
        return json.load(f)


DATA = load_data()
HOTEL = DATA["hotel_kanchan"]
PG = DATA["green_nest_pg"]


# ------------------------------------------------------------ database
def connect() -> sqlite3.Connection:
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS bookings (
            booking_id   TEXT PRIMARY KEY,
            business     TEXT NOT NULL,
            resource_id  TEXT NOT NULL,
            guest_name   TEXT NOT NULL,
            phone_last4  TEXT NOT NULL,
            start_date   TEXT NOT NULL,
            end_date     TEXT NOT NULL,
            details      TEXT,
            status       TEXT NOT NULL DEFAULT 'confirmed',
            request_key  TEXT UNIQUE,
            created_at   TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS slots (
            resource_id  TEXT NOT NULL,
            slot         TEXT NOT NULL,
            booking_id   TEXT NOT NULL,
            UNIQUE (resource_id, slot)
        );
    """)
    return db


def reset_database() -> None:
    """Start with an empty bookings file (used by demos and tests)."""
    if DB_PATH.exists():
        DB_PATH.unlink()
    connect().close()


def _new_id(db, prefix: str) -> str:
    count = db.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
    return f"{prefix}-{1001 + count}"


def _taken(db, resource_id: str, slots: list[str]) -> bool:
    marks = ",".join("?" * len(slots))
    row = db.execute(
        f"SELECT 1 FROM slots WHERE resource_id = ? AND slot IN ({marks}) LIMIT 1",
        [resource_id, *slots],
    ).fetchone()
    return row is not None


# --------------------------------------------------------------- dates
def _parse_dates(date_from: str, date_to: str):
    try:
        start = date.fromisoformat(date_from)
        end = date.fromisoformat(date_to)
    except ValueError:
        return None, None, "Please give dates as YYYY-MM-DD, for example 2027-01-12."
    if end <= start:
        return None, None, "The check-out date must be after the check-in date."
    if start < date.today():
        return None, None, "That check-in date is in the past."
    if (end - start).days > MAX_NIGHTS:
        return None, None, f"Phone bookings are limited to {MAX_NIGHTS} nights."
    return start, end, None


def _nights(start: date, end: date) -> list[str]:
    return [(start + timedelta(days=i)).isoformat() for i in range((end - start).days)]


def _check_phone(phone_last4) -> str | None:
    phone_last4 = str(phone_last4)              # the brain may send 4821 as a number
    if not (len(phone_last4) == 4 and phone_last4.isdigit()):
        return "We only store the last 4 digits of the phone number, for example 4821."
    return None


# ---------------------------------------------------------- hotel tools
def check_availability(date_from: str, date_to: str, room_type: str = "", guests: int = 1) -> dict:
    start, end, error = _parse_dates(date_from, date_to)
    if error:
        return {"ok": False, "error": error}
    nights = _nights(start, end)
    db = connect()
    free = []
    for room in HOTEL["rooms"]:
        info = HOTEL["room_types"][room["type"]]
        if room_type and room["type"] != room_type.lower():
            continue
        if int(guests) > info["max_guests"]:
            continue
        if not _taken(db, room["id"], nights):
            free.append({
                "room_id": room["id"],
                "type": room["type"],
                "price_per_night": info["price_per_night"],
                "nights": len(nights),
                "total": info["price_per_night"] * len(nights),
            })
    db.close()
    return {"ok": True, "date_from": date_from, "date_to": date_to, "available": free}


def book_room(name: str, phone_last4: str, room_id: str, check_in: str, check_out: str) -> dict:
    error = _check_phone(phone_last4)
    if error:
        return {"ok": False, "error": error}
    phone_last4 = str(phone_last4)
    room = next((r for r in HOTEL["rooms"] if r["id"] == str(room_id)), None)
    if room is None:
        return {"ok": False, "error": f"There is no room {room_id} at {HOTEL['name']}."}
    start, end, error = _parse_dates(check_in, check_out)
    if error:
        return {"ok": False, "error": error}

    nights = _nights(start, end)
    key = f"hotel|{name.strip().lower()}|{phone_last4}|{room_id}|{check_in}|{check_out}"
    db = connect()
    old = db.execute(
        "SELECT * FROM bookings WHERE request_key = ? AND status = 'confirmed'", [key]
    ).fetchone()
    if old:                                   # same request again: same answer
        db.close()
        return {"ok": True, "booking_id": old["booking_id"], "already_booked": True,
                "message": "This booking already exists. No second booking was made."}

    price = HOTEL["room_types"][room["type"]]["price_per_night"]
    booking_id = _new_id(db, "HK")
    try:
        with db:                              # all rows are saved, or none are
            db.execute(
                "INSERT INTO bookings VALUES (?,?,?,?,?,?,?,?, 'confirmed', ?, ?)",
                [booking_id, "hotel_kanchan", room["id"], name.strip(), phone_last4,
                 check_in, check_out,
                 json.dumps({"type": room["type"], "total": price * len(nights)}),
                 key, datetime.now().isoformat(timespec="seconds")],
            )
            for night in nights:
                db.execute("INSERT INTO slots VALUES (?,?,?)", [room["id"], night, booking_id])
    except sqlite3.IntegrityError:
        db.close()
        return {"ok": False, "error": f"Room {room_id} was just taken for those dates. Please check again."}
    db.close()
    return {"ok": True, "booking_id": booking_id, "room_id": room["id"], "type": room["type"],
            "check_in": check_in, "check_out": check_out, "nights": len(nights),
            "total": price * len(nights), "payment": HOTEL["payment_rule"]}


def cancel_booking(booking_id: str) -> dict:
    db = connect()
    row = db.execute("SELECT status FROM bookings WHERE booking_id = ?", [booking_id]).fetchone()
    if row is None:
        db.close()
        return {"ok": False, "error": f"No booking found with id {booking_id}."}
    if row["status"] == "cancelled":
        db.close()
        return {"ok": True, "booking_id": booking_id, "message": "This booking was already cancelled."}
    with db:
        db.execute("UPDATE bookings SET status = 'cancelled' WHERE booking_id = ?", [booking_id])
        db.execute("DELETE FROM slots WHERE booking_id = ?", [booking_id])
    db.close()
    return {"ok": True, "booking_id": booking_id, "message": "Booking cancelled."}


# ------------------------------------------------------------- PG tools
def _months(move_in: date, months: int) -> list[str]:
    out, year, month = [], move_in.year, move_in.month
    for _ in range(months):
        out.append(f"{year:04d}-{month:02d}")
        month += 1
        if month == 13:
            year, month = year + 1, 1
    return out


def check_pg_beds(move_in: str, sharing: str = "", months: int = 1) -> dict:
    try:
        start = date.fromisoformat(move_in)
    except ValueError:
        return {"ok": False, "error": "Please give the move-in date as YYYY-MM-DD."}
    slots = _months(start, int(months))
    db = connect()
    free = [
        {"bed_id": bed["id"], "sharing": bed["sharing"],
         "rent_per_month": PG["sharing_types"][bed["sharing"]]["rent_per_month"]}
        for bed in PG["beds"]
        if (not sharing or bed["sharing"] == sharing.lower()) and not _taken(db, bed["id"], slots)
    ]
    db.close()
    return {"ok": True, "move_in": move_in, "months": int(months), "available": free,
            "food_per_month": PG["food_per_month"], "deposit_rule": PG["deposit_rule"]["text"]}


def book_pg_bed(name: str, phone_last4: str, bed_id: str, move_in: str,
                months: int = 1, food: bool = False) -> dict:
    error = _check_phone(phone_last4)
    if error:
        return {"ok": False, "error": error}
    phone_last4 = str(phone_last4)
    bed = next((b for b in PG["beds"] if b["id"] == bed_id), None)
    if bed is None:
        return {"ok": False, "error": f"There is no bed {bed_id} at {PG['name']}."}
    try:
        start = date.fromisoformat(move_in)
    except ValueError:
        return {"ok": False, "error": "Please give the move-in date as YYYY-MM-DD."}

    slots = _months(start, int(months))
    rent = PG["sharing_types"][bed["sharing"]]["rent_per_month"]
    monthly = rent + (PG["food_per_month"] if food else 0)
    deposit = rent * PG["deposit_rule"]["months_of_rent"]       # fixed rule from the data file
    key = f"pg|{name.strip().lower()}|{phone_last4}|{bed_id}|{move_in}|{months}|{bool(food)}"
    db = connect()
    old = db.execute(
        "SELECT booking_id FROM bookings WHERE request_key = ? AND status = 'confirmed'", [key]
    ).fetchone()
    if old:
        db.close()
        return {"ok": True, "booking_id": old["booking_id"], "already_booked": True}
    booking_id = _new_id(db, "GN")
    try:
        with db:
            db.execute(
                "INSERT INTO bookings VALUES (?,?,?,?,?,?,?,?, 'confirmed', ?, ?)",
                [booking_id, "green_nest_pg", bed_id, name.strip(), phone_last4,
                 slots[0], slots[-1],
                 json.dumps({"food": bool(food), "monthly": monthly, "deposit": deposit}),
                 key, datetime.now().isoformat(timespec="seconds")],
            )
            for slot in slots:
                db.execute("INSERT INTO slots VALUES (?,?,?)", [bed_id, slot, booking_id])
    except sqlite3.IntegrityError:
        db.close()
        return {"ok": False, "error": f"Bed {bed_id} was just taken. Please check again."}
    db.close()
    return {"ok": True, "booking_id": booking_id, "bed_id": bed_id, "move_in": move_in,
            "months": int(months), "food": bool(food), "monthly_payment": monthly,
            "deposit": deposit, "payment": "Rent and deposit are paid to the PG office, never over the phone."}


# ------------------------------------------- tool descriptions for the LLM
def _tool(name, description, properties, required):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties, "required": required}}}


HOTEL_TOOLS = [
    _tool("check_availability",
          "Find free rooms at Hotel Kanchan for a date range. Always call this before quoting any price.",
          {"date_from": {"type": "string", "description": "Check-in date, YYYY-MM-DD"},
           "date_to": {"type": "string", "description": "Check-out date, YYYY-MM-DD"},
           "room_type": {"type": "string", "enum": ["standard", "deluxe", "family", ""],
                         "description": "Room type, or empty for any"},
           "guests": {"type": "integer", "description": "Number of guests"}},
          ["date_from", "date_to"]),
    _tool("book_room",
          "Book one room. Only call this after the caller has said yes to the exact room, dates and price.",
          {"name": {"type": "string"},
           "phone_last4": {"type": "string", "description": "Last 4 digits of the caller's phone only"},
           "room_id": {"type": "string"},
           "check_in": {"type": "string", "description": "YYYY-MM-DD"},
           "check_out": {"type": "string", "description": "YYYY-MM-DD"}},
          ["name", "phone_last4", "room_id", "check_in", "check_out"]),
    _tool("cancel_booking", "Cancel a booking by its booking id, for example HK-1001.",
          {"booking_id": {"type": "string"}}, ["booking_id"]),
]

PG_TOOLS = [
    _tool("check_pg_beds",
          "Find free beds at Green Nest PG from a move-in date. Always call this before quoting rent.",
          {"move_in": {"type": "string", "description": "YYYY-MM-DD"},
           "sharing": {"type": "string", "enum": ["single", "double", "triple", ""]},
           "months": {"type": "integer"}},
          ["move_in"]),
    _tool("book_pg_bed",
          "Book one PG bed. Only call this after the caller has said yes to the bed, rent, food and deposit.",
          {"name": {"type": "string"}, "phone_last4": {"type": "string"},
           "bed_id": {"type": "string"}, "move_in": {"type": "string"},
           "months": {"type": "integer"}, "food": {"type": "boolean"}},
          ["name", "phone_last4", "bed_id", "move_in"]),
]

HANDLERS = {
    "check_availability": check_availability,
    "book_room": book_room,
    "cancel_booking": cancel_booking,
    "check_pg_beds": check_pg_beds,
    "book_pg_bed": book_pg_bed,
}
