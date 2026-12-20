"""Chapter 3: Python in one afternoon, using hotel data.

    python 01_python_basics/basics.py          (runs every example)
    python 01_python_basics/basics.py --finder (asks you questions)
"""
import json
import sys
from pathlib import Path

# 3.1 Variables and strings: a name for a value; text
hotel_name = "Hotel Kanchan"
city = "Siliguri"
rooms_free = 3
print(f"3.1  {hotel_name} in {city} has {rooms_free} rooms free")

greeting = "namaste, welcome to " + hotel_name
print("3.1 ", greeting.upper(), "| letters:", len(greeting))

# 3.2 Lists and dictionaries
rooms = [
    {"id": 101, "type": "standard", "price": 1800},
    {"id": 104, "type": "deluxe", "price": 2500},
    {"id": 201, "type": "family", "price": 4200},
]
print("3.2  first room:", rooms[0], "| deluxe price:", rooms[1]["price"])

# 3.3 if / else, and loops
budget = 2000
for room in rooms:
    if room["price"] <= budget:
        print(f"3.3  Room {room['id']} fits a budget of {budget}")
    else:
        print(f"3.3  Room {room['id']} costs {room['price']}, more than {budget}")


# 3.4 Functions: a named recipe you can reuse
def total_cost(price_per_night, nights):
    return price_per_night * nights


print("3.4  deluxe for 2 nights costs", total_cost(2500, 2))

# 3.5 Reading JSON: the real room list lives in data/rooms.json
data_file = Path(__file__).resolve().parent.parent / "data" / "rooms.json"
with open(data_file, encoding="utf-8") as f:
    data = json.load(f)
hotel = data["hotel_kanchan"]
print("3.5 ", hotel["name"], "has", len(hotel["rooms"]), "rooms of",
      len(hotel["room_types"]), "types")


# 3.6 Mini project: a text-only room finder
def find_rooms(room_type, guests):
    matches = []
    for room in hotel["rooms"]:
        info = hotel["room_types"][room["type"]]
        if room["type"] == room_type and guests <= info["max_guests"]:
            matches.append((room["id"], info["price_per_night"]))
    return matches


if "--finder" in sys.argv:
    wanted = input("Room type (standard, deluxe, family): ").strip().lower()
    people = int(input("How many guests? "))
else:
    wanted, people = "deluxe", 2
    print(f"3.6  Finder demo: type={wanted}, guests={people}")

found = find_rooms(wanted, people)
if found:
    for room_id, price in found:
        print(f"     Room {room_id}: {price} rupees a night")
else:
    print("     Sorry, no room matches. Try another type or fewer guests.")
