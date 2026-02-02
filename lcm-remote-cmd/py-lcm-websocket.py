#!/usr/bin/env python3
"""
WebSocket -> LCM bridge.
Listens on ws://0.0.0.0:8765 and publishes received text messages (utf-8) to LCM channel ROBO_CMDS.
Set LCM_DEFAULT_URL if you need a specific multicast address/ttl, e.g.
export LCM_DEFAULT_URL='udpm://239.255.76.67:7667?ttl=2'
"""
import asyncio
import websockets
import lcm
import json


CHANNEL = "/shatapadi/CMDS"
LCM_URL = 'udpm://239.255.76.67:7667?ttl=2'
lc = lcm.LCM(LCM_URL) if LCM_URL else lcm.LCM()
print("LCM URL:", LCM_URL or "(default)")

async def handler(ws):
    peer = ws.remote_address
    print("WS client connected:", peer)
    try:
        async for msg in ws:
            # Publish to LCM
            print(type(msg))
            msgDict = json.loads(msg)
            print(msgDict)
            

            # if isinstance(msg, str):
            #     payload = msg.encode('utf-8')
            # else:
            #     payload = bytes(msg)
            # lc.publish(CHANNEL, payload)   # publish raw bytes to LCM channel
            # print("Published ->", CHANNEL, msg)
            # optional: acknowledge back to UI
            print("Received message from", peer, ":", msg)
            await ws.send("OK")
    except websockets.exceptions.ConnectionClosed:
        print("WS client disconnected:", peer)

async def main():
    print("Starting WebSocket server on :8765")
    async with websockets.serve(handler, "0.0.0.0", 8765, origins=None):
        await asyncio.Future()  # run forever

if __name__ == "__main__":
    asyncio.run(main())
