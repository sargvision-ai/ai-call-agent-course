"""Done-when checks for Chapter 7: my_agent/say.py"""
from _load import check, done, load

m = load("my_agent/say.py", "shared/say.py")
check("2500 -> 'two thousand five hundred'", lambda: m.number_to_words(2500) == "two thousand five hundred")
check("125000 -> 'one lakh twenty five thousand'", lambda: m.number_to_words(125000) == "one lakh twenty five thousand")
check("15000000 -> 'one crore fifty lakh'", lambda: m.number_to_words(15000000) == "one crore fifty lakh")
check("speakable turns ₹2,500 into words",
      lambda: m.speakable("It is ₹2,500 a night.") == "It is two thousand five hundred rupees a night.")
check("speakable turns 2027-01-12 into 'twelfth January'",
      lambda: m.speakable("from 2027-01-12") == "from twelfth January")
done("speech helper")
