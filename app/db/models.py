from datetime import datetime
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db.database import Base


class Rider(Base):
    __tablename__ = "riders"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    phone = Column(String, unique=True, index=True, nullable=False)
    status = Column(String, default="AVAILABLE")  # AVAILABLE, BUSY, OFFLINE
    current_lat = Column(Float, nullable=True)
    current_lng = Column(Float, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    orders = relationship("Order", back_populates="rider")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String, nullable=False)
    pickup_address = Column(String, nullable=False)
    drop_address = Column(String, nullable=False)
    status = Column(String, default="CREATED")  # CREATED, ASSIGNED, PICKED_UP, DELIVERED, CANCELLED
    rider_id = Column(Integer, ForeignKey("riders.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    rider = relationship("Rider", back_populates="orders")