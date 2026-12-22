# Chapter 14: put the agent on a real phone line (optional, with an adult)

This step is optional. Everything else in the course works in the browser
test room without a phone number.

## The three pieces

| Piece | What does it | Cost |
|---|---|---|
| Plivo | The phone company: owns the number, answers, streams the sound | Free trial credit, then per minute |
| Cloudflare quick tunnel | Gives your laptop a temporary public web address | Free, no account |
| Pipecat | Runs your agent, the same pipeline as Chapter 9 | Free, open source |

## Who can do this

Plivo rents Indian phone numbers only to businesses registered in India, after
KYC. It asks for a business registration certificate (certificate of
incorporation, or Udyam registration) and a tax registration such as GST
(Plivo India KYC page, checked 22 December 2026). A student cannot sign up
alone. A parent with a registered business, a school, a college or a
mentor's company can.

## Steps (with the adult's account)

1. Add these lines to `.env` (the ID and token are on the Plivo console home page, cx.plivo.com):

   ```
   AUDIO_RATE=8000
   PLIVO_AUTH_ID=paste-the-auth-id-here
   PLIVO_AUTH_TOKEN=paste-the-auth-token-here
   ```

2. Install `cloudflared` from try.cloudflare.com, then in one terminal:

   ```
   cloudflared tunnel --url http://localhost:7860
   ```

   Copy the address it prints, for example `river-sand-plum.trycloudflare.com`.

3. In a second terminal, from the course folder:

   ```
   python 08_tools_booking/agent_booking.py --voice -t plivo -x river-sand-plum.trycloudflare.com
   ```

4. In the Plivo console, create an application with **Answer URL**
   `https://river-sand-plum.trycloudflare.com/` (method POST), and attach the
   rented number to it.

5. Ask someone who has agreed to help to call the number.

The tunnel address changes each time you restart `cloudflared`. Update `-x`
and the Answer URL when it does.

## Safety rules for real calls

- Test only with family or classmates who have agreed to take part.
- The agent must say it is an AI at the start of every call.
- Do not let the agent call people. This course only answers incoming calls.
- Every minute costs money. Set a spending limit in the dashboard first.
- Stop the agent and the tunnel when you are not testing.
