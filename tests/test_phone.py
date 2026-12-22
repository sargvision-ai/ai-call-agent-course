"""Chapter 14 check, without a phone or an internet connection.

    python tests/test_phone.py

Starts the agent in Plivo phone mode, asks it for the answer instructions the
way Plivo does, then sends a pretend "call started" message and checks that
the phone pipeline is built. No real call, no cost.
"""
import asyncio
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

COURSE = Path(__file__).resolve().parent.parent
HOST = "test-tunnel.trycloudflare.com"


def port_in_use() -> bool:
    import socket
    with socket.socket() as sock:
        return sock.connect_ex(("127.0.0.1", 7860)) == 0


def main():
    for _ in range(30):                           # an earlier test room may still be closing
        if not port_in_use():
            break
        time.sleep(1)
    else:
        raise SystemExit("Port 7860 is busy. Close the browser test room (Ctrl+C) and try again.")
    env = dict(os.environ, SARVAM_API_KEY="test-not-a-real-key", AUDIO_RATE="8000",
               PLIVO_AUTH_ID="test", PLIVO_AUTH_TOKEN="test", PYTHONWARNINGS="ignore")
    (COURSE / "output").mkdir(exist_ok=True)
    log = open(COURSE / "output" / "phone_test.log", "w")
    server = subprocess.Popen([sys.executable, "08_tools_booking/agent_booking.py", "--voice", "-t", "plivo", "-x", HOST],
                              cwd=COURSE, env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        xml = ""
        for _ in range(60):                       # wait up to 60 s for the server to start
            time.sleep(1)
            try:
                req = urllib.request.Request("http://localhost:7860/", method="POST", data=b"")
                xml = urllib.request.urlopen(req, timeout=3).read().decode()
                break
            except OSError:
                continue
        assert f"wss://{HOST}/ws" in xml and "<Stream" in xml, f"Answer instructions were wrong: {xml!r}"
        print("ok    Plivo gets answer instructions that point at the tunnel")

        import websockets

        async def call():
            async with websockets.connect("ws://localhost:7860/ws") as ws:
                await ws.send(json.dumps({"event": "start", "sequenceNumber": 0, "start": {
                    "callId": "test-call", "streamId": "test-stream", "tracks": ["inbound"],
                    "mediaFormat": {"encoding": "audio/x-mulaw", "sampleRate": 8000}}}))
                await asyncio.sleep(5)
        asyncio.run(call())
        time.sleep(1)
        text = (COURSE / "output" / "phone_test.log").read_text()
        assert "telephony provider: plivo" in text, "The agent did not recognise a Plivo call"
        print("ok    a Plivo call start is recognised")
        assert "SarvamRealtimeSTTService" in text and "SarvamTTSService" in text, "The phone pipeline was not built"
        print("ok    the phone call joins the same ears, brain and mouth pipeline")
        print("\n3 checks passed")
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
        log.close()


if __name__ == "__main__":
    main()
