from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from app.api import orders, riders
from app.core.config import settings
from app.core.ws_manager import manager
from app.db import models  # noqa: F401
from app.db.database import Base, engine

Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.PROJECT_NAME)

app.include_router(riders.router)
app.include_router(orders.router)


@app.get("/health")
def health_check():
    return {"status": "ok", "project": settings.PROJECT_NAME}


@app.websocket("/ws/orders/{order_id}")
async def track_order_ws(websocket: WebSocket, order_id: int):
    await manager.connect(order_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(order_id, websocket)