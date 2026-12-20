"""Answer key for Chapter 3's prompt card: the room finder as a reusable function."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "rooms.json"


def find_rooms(room_type: str, guests: int) -> list[tuple[str, int]]:
    """Return (room id, price per night) for every room of this type that fits the guests."""
    with open(DATA, encoding="utf-8") as f:
        hotel = json.load(f)["hotel_kanchan"]
    matches = []
    for room in hotel["rooms"]:
        info = hotel["room_types"][room["type"]]
        if room["type"] == room_type.strip().lower() and guests <= info["max_guests"]:
            matches.append((room["id"], info["price_per_night"]))
    return matches


if __name__ == "__main__":
    wanted = input("Room type (standard, deluxe, family): ")
    people = int(input("How many guests? "))
    for room_id, price in find_rooms(wanted, people) or [("none", 0)]:
        print(f"Room {room_id}: {price} rupees a night" if room_id != "none" else "Sorry, no room matches.")
