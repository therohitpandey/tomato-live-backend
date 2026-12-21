from typing import Dict, List
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        # order_id -> list of active WebSocket connections
        self.active_connections: Dict[int, List[WebSocket]] = {}

    async def connect(self, order_id: int, websocket: WebSocket):
        await websocket.accept()
        if order_id not in self.active_connections:
            self.active_connections[order_id] = []
        self.active_connections[order_id].append(websocket)

    def disconnect(self, order_id: int, websocket: WebSocket):
        if order_id in self.active_connections:
            if websocket in self.active_connections[order_id]:
                self.active_connections[order_id].remove(websocket)
            if not self.active_connections[order_id]:
                del self.active_connections[order_id]

    async def broadcast(self, order_id: int, message: dict):
        if order_id in self.active_connections:
            for connection in list(self.active_connections[order_id]):
                try:
                    await connection.send_json(message)
                except Exception:
                    self.disconnect(order_id, connection)


manager = ConnectionManager()