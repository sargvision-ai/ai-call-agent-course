"""Done-when checks for Chapter 3: my_agent/room_finder.py

    python checks/check_ch03.py              (checks your file)
    python checks/check_ch03.py --reference  (checks the answer key)
"""
from _load import check, done, load

m = load("my_agent/room_finder.py", "solutions/room_finder.py")
check("find_rooms exists", lambda: callable(m.find_rooms))
check("deluxe for 2 guests -> rooms 104, 105, 106",
      lambda: [r[0] for r in m.find_rooms("deluxe", 2)] == ["104", "105", "106"])
check("each result is (room id, price per night) with the price from rooms.json",
      lambda: m.find_rooms("deluxe", 2)[0] == ("104", 2500))
check("standard for 3 guests -> nothing (standard rooms hold 2)", lambda: m.find_rooms("standard", 3) == [])
check("capital letters work: 'Family' finds family rooms", lambda: len(m.find_rooms("Family", 4)) == 2)
done("room finder")
