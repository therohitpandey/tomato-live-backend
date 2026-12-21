from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.ws_manager import manager
from app.db.database import get_db
from app.db.models import Order, Rider

router = APIRouter(prefix="/riders", tags=["Riders"])


class RiderCreate(BaseModel):
    name: str
    phone: str
    current_lat: Optional[float] = None
    current_lng: Optional[float] = None


class RiderLocationUpdate(BaseModel):
    current_lat: float
    current_lng: float
    status: Optional[str] = None  # AVAILABLE, BUSY, OFFLINE


@router.post("/", status_code=201)
def create_rider(payload: RiderCreate, db: Session = Depends(get_db)):
    existing = db.query(Rider).filter(Rider.phone == payload.phone).first()
    if existing:
        raise HTTPException(status_code=400, detail="Phone number already registered")

    rider = Rider(
        name=payload.name,
        phone=payload.phone,
        current_lat=payload.current_lat,
        current_lng=payload.current_lng,
    )
    db.add(rider)
    db.commit()
    db.refresh(rider)
    return rider


@router.get("/")
def list_riders(db: Session = Depends(get_db)):
    return db.query(Rider).all()


@router.patch("/{rider_id}/location")
async def update_rider_location(
    rider_id: int, payload: RiderLocationUpdate, db: Session = Depends(get_db)
):
    rider = db.query(Rider).filter(Rider.id == rider_id).first()
    if not rider:
        raise HTTPException(status_code=404, detail="Rider not found")

    rider.current_lat = payload.current_lat
    rider.current_lng = payload.current_lng
    if payload.status:
        rider.status = payload.status
    db.commit()
    db.refresh(rider)

    # Active orders dhoondh kar unke WebSocket subscribers ko live location bhejo
    active_orders = (
        db.query(Order)
        .filter(
            Order.rider_id == rider.id,
            Order.status.in_(["ASSIGNED", "PICKED_UP"]),
        )
        .all()
    )
    for order in active_orders:
        await manager.broadcast(
            order.id,
            {
                "event": "LOCATION_UPDATE",
                "order_id": order.id,
                "rider_id": rider.id,
                "lat": rider.current_lat,
                "lng": rider.current_lng,
                "status": order.status,
            },
        )

    return rider