from typing import DefaultDict
from collections import defaultdict
from fastapi import WebSocket

class Hub:
    def __init__(self):
        self.rooms: DefaultDict[str, set[WebSocket]] = defaultdict(set)
    async def connect(self, room: str, ws: WebSocket):
        await ws.accept(); self.rooms[room].add(ws)
    def disconnect(self, room: str, ws: WebSocket):
        self.rooms[room].discard(ws)
    async def broadcast(self, room: str, payload: dict):
        dead=[]
        for ws in list(self.rooms.get(room,set())):
            try: await ws.send_json(payload)
            except Exception: dead.append(ws)
        for ws in dead: self.disconnect(room, ws)
hub = Hub()
