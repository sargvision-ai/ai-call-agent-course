"""Connect to the local Pipecat runner as a browser would (WebRTC offer), send silence."""
import asyncio, json, sys, urllib.request
from aiortc import RTCPeerConnection, RTCSessionDescription
from aiortc.mediastreams import AudioStreamTrack

async def main():
    pc = RTCPeerConnection()
    pc.addTrack(AudioStreamTrack())          # silent microphone
    pc.addTransceiver("video", direction="recvonly")
    pc.createDataChannel("chat")
    await pc.setLocalDescription(await pc.createOffer())
    await asyncio.sleep(1)
    body = json.dumps({"sdp": pc.localDescription.sdp, "type": "offer"}).encode()
    req = urllib.request.Request("http://localhost:7860/api/offer", data=body,
                                 headers={"Content-Type": "application/json"})
    answer = json.loads(urllib.request.urlopen(req, timeout=20).read())
    await pc.setRemoteDescription(RTCSessionDescription(answer["sdp"], answer["type"]))
    print("answer received, pc_id:", answer.get("pc_id"))
    await asyncio.sleep(10)
    print("connection state:", pc.connectionState)
    await pc.close()

asyncio.run(main())
