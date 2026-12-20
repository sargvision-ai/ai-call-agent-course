"""Done-when checks for Chapter 12: my_agent/guards.py"""
from _load import check, done, load

m = load("my_agent/guards.py", "solutions/guards.py")
check("a card number is removed",
      lambda: "4111" not in m.remove_secret_numbers("My card is 4111 1111 1111 1111 ok"))
check("an Aadhaar-style 12-digit number is removed",
      lambda: "2345" not in m.remove_secret_numbers("Aadhaar 2345 6789 0123"))
check("a normal sentence is left alone",
      lambda: m.remove_secret_numbers("Two guests on 12 January") == "Two guests on 12 January")
check("the last 4 digits (4821) are NOT removed",
      lambda: "4821" in m.remove_secret_numbers("last four digits 4821"))
check("a reply with a real price is safe", lambda: m.reply_is_safe("It is ₹2,500 a night.", {2500, 5000}))
check("a reply with an invented price is NOT safe", lambda: not m.reply_is_safe("Only ₹999 tonight!", {2500}))
check("a reply that claims to be human is NOT safe", lambda: not m.reply_is_safe("Yes, I am a human.", set()))
done("safety guards")
