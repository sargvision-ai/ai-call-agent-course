# Chapter 14: put the agent on a real phone line (optional, with an adult)

This step is optional. Everything else in the course works in the browser
test room without a phone number.

## Who can do this

Indian phone numbers for software are sold only to registered businesses.
Exotel and Plivo both ask for business KYC documents (for example the
certificate of incorporation, business PAN and GST certificate). A student
cannot sign up alone. Ask a teacher, a school, or a mentor's company that
already has an account to help.

Twilio's India guidelines (checked 20 December 2026) say calls to Indian
numbers can only come from international numbers, so this book uses Exotel
or Plivo for India.

## How a phone call reaches your code

1. A caller dials the business number.
2. The phone company (Exotel or Plivo) answers and opens a **WebSocket** to
   your computer: a two-way line that carries the call audio as numbers.
3. Your agent runs the same pipeline as in Chapter 9. Only the transport
   changes: phone audio instead of browser audio.
4. Phone audio is 8,000 samples per second, so set `AUDIO_RATE=8000` in `.env`.

Your computer needs a public web address so the phone company can reach it.
For testing, the adult can use a tunnel tool such as ngrok.

## Run it (with the adult's account)

```
# In .env
AUDIO_RATE=8000

# Exotel
python 08_tools_booking/agent_booking.py --voice -t exotel
# Plivo or Twilio need the public address of the tunnel:
python 08_tools_booking/agent_booking.py --voice -t plivo -x your-name.ngrok.io
```

Then, in the phone company's dashboard, point the number's voice settings at
the WebSocket address that Pipecat prints when it starts.

## Safety rules for real calls

- Test only with family or classmates who have agreed to take part.
- The agent must say it is an AI at the start of every call.
- Do not let the agent call people. This course only answers incoming calls.
- Every minute costs money. Set a spending limit in the dashboard first.
