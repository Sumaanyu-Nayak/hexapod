import asyncio
import websockets
import json

async def handler(websocket):
    print("Remote connected!")
    async for message in websocket:
        data = json.loads(message)
        print(f"Received: {data}")

async def main():
    async with websockets.serve(handler, "0.0.0.0", 8080):
        print("WebSocket server running on ws://0.0.0.0:8080")
        await asyncio.Future()

asyncio.run(main())