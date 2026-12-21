import math
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.ws_manager import manager
from app.db.database import get_db
from app.db.models import Order, Rider

router = APIRouter(prefix="/orders", tags=["Orders"])

ALLOWED_TRANSITIONS = {
    "CREATED": {"CANCELLED"},
    "ASSIGNED": {"PICKED_UP", "CANCELLED"},
    "PICKED_UP": {"DELIVERED"},
    "DELIVERED": set(),
    "CANCELLED": set(),
}


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0  # Earth radius in km
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)
    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    a = min(1.0, max(0.0, a))
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


class OrderCreate(BaseModel):
    customer_name: str
    pickup_address: str
    drop_address: str


class OrderStatusUpdate(BaseModel):
    status: str  # PICKED_UP, DELIVERED, CANCELLED


class AutoAssignRequest(BaseModel):
    pickup_lat: float = Field(..., ge=-90, le=90)
    pickup_lng: float = Field(..., ge=-180, le=180)


@router.post("/", status_code=201)
def create_order(payload: OrderCreate, db: Session = Depends(get_db)):
    order = Order(
        customer_name=payload.customer_name,
        pickup_address=payload.pickup_address,
        drop_address=payload.drop_address,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@router.get("/")
def list_orders(db: Session = Depends(get_db)):
    return db.query(Order).all()


@router.get("/{order_id}")
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.post("/{order_id}/assign/{rider_id}")
async def assign_rider(order_id: int, rider_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status != "CREATED":
        raise HTTPException(
            status_code=400,
            detail=f"Order cannot be assigned from status {order.status}",
        )

    rider = db.query(Rider).filter(Rider.id == rider_id).first()
    if not rider:
        raise HTTPException(status_code=404, detail="Rider not found")

    updated_rider = (
        db.query(Rider)
        .filter(Rider.id == rider.id, Rider.status == "AVAILABLE")
        .update({"status": "BUSY"}, synchronize_session=False)
    )
    if updated_rider == 0:
        db.rollback()
        raise HTTPException(status_code=400, detail="Rider is not available")

    updated_order = (
        db.query(Order)
        .filter(Order.id == order.id, Order.status == "CREATED")
        .update(
            {"rider_id": rider.id, "status": "ASSIGNED"},
            synchronize_session=False,
        )
    )
    if updated_order == 0:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Order was already assigned or changed",
        )

    db.commit()
    db.refresh(order)

    await manager.broadcast(
        order.id,
        {
            "event": "ORDER_ASSIGNED",
            "order_id": order.id,
            "rider_id": rider.id,
            "status": order.status,
        },
    )
    return order


@router.post("/{order_id}/auto-assign")
async def auto_assign_rider(
    order_id: int, payload: AutoAssignRequest, db: Session = Depends(get_db)
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status != "CREATED":
        raise HTTPException(
            status_code=400,
            detail=f"Order cannot be assigned from status {order.status}",
        )

    available_riders = (
        db.query(Rider)
        .filter(
            Rider.status == "AVAILABLE",
            Rider.current_lat.isnot(None),
            Rider.current_lng.isnot(None),
        )
        .all()
    )
    if not available_riders:
        raise HTTPException(
            status_code=404,
            detail="No available rider with location found",
        )

    candidates = [
        (
            haversine_km(
                payload.pickup_lat,
                payload.pickup_lng,
                r.current_lat,
                r.current_lng,
            ),
            r,
        )
        for r in available_riders
    ]
    candidates.sort(key=lambda item: item[0])

    chosen_rider = None
    chosen_distance = None
    for distance, rider in candidates:
        updated_rider = (
            db.query(Rider)
            .filter(Rider.id == rider.id, Rider.status == "AVAILABLE")
            .update({"status": "BUSY"}, synchronize_session=False)
        )
        if updated_rider == 1:
            updated_order = (
                db.query(Order)
                .filter(Order.id == order.id, Order.status == "CREATED")
                .update(
                    {"rider_id": rider.id, "status": "ASSIGNED"},
                    synchronize_session=False,
                )
            )
            if updated_order == 0:
                db.rollback()
                raise HTTPException(
                    status_code=409,
                    detail="Order was already assigned or changed",
                )
            db.commit()
            db.refresh(order)
            db.refresh(rider)
            chosen_rider = rider
            chosen_distance = distance
            break

    if chosen_rider is None:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="All available riders were just assigned, please retry",
        )

    await manager.broadcast(
        order.id,
        {
            "event": "ORDER_ASSIGNED",
            "order_id": order.id,
            "rider_id": chosen_rider.id,
            "distance_km": round(chosen_distance, 2),
            "status": order.status,
        },
    )

    return {
        "order_id": order.id,
        "status": order.status,
        "rider_id": chosen_rider.id,
        "rider_name": chosen_rider.name,
        "distance_km": round(chosen_distance, 2),
    }


@router.patch("/{order_id}/status")
async def update_order_status(
    order_id: int, payload: OrderStatusUpdate, db: Session = Depends(get_db)
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    new_status = payload.status.strip().upper()
    allowed = ALLOWED_TRANSITIONS.get(order.status, set())
    if new_status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Invalid status transition from {order.status} to {new_status}. "
                f"Allowed: {sorted(allowed)}"
            ),
        )

    order.status = new_status
    if new_status in ("DELIVERED", "CANCELLED") and order.rider_id:
        rider = db.query(Rider).filter(Rider.id == order.rider_id).first()
        if rider:
            rider.status = "AVAILABLE"

    db.commit()
    db.refresh(order)

    await manager.broadcast(
        order.id,
        {
            "event": "STATUS_UPDATE",
            "order_id": order.id,
            "rider_id": order.rider_id,
            "status": order.status,
        },
    )
    return order