import os
import tempfile
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.database import Base, get_db

# Separate temporary DB so tomato_live.db stays untouched
db_fd, db_path = tempfile.mkstemp(suffix=".db")
os.close(db_fd)
TEST_DATABASE_URL = f"sqlite:///{db_path}"

engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


client = TestClient(app)


def test_create_and_get_order():
    res = client.post(
        "/orders/",
        json={
            "customer_name": "Rohit",
            "pickup_address": "MP Nagar, Bhopal",
            "drop_address": "Habib Ganj, Bhopal",
        },
    )
    assert res.status_code == 201
    order = res.json()
    assert order["status"] == "CREATED"

    get_res = client.get(f"/orders/{order['id']}")
    assert get_res.status_code == 200
    assert get_res.json()["customer_name"] == "Rohit"


def test_auto_assign_picks_nearest_rider():
    # Far rider
    client.post(
        "/riders/",
        json={
            "name": "Vikram",
            "phone": "9999999901",
            "current_lat": 23.3000,
            "current_lng": 77.5000,
        },
    )
    # Near rider
    near_res = client.post(
        "/riders/",
        json={
            "name": "Amit",
            "phone": "9999999902",
            "current_lat": 23.2350,
            "current_lng": 77.4340,
        },
    )
    near_rider_id = near_res.json()["id"]

    order_res = client.post(
        "/orders/",
        json={
            "customer_name": "Aman",
            "pickup_address": "MP Nagar",
            "drop_address": "Arera Colony",
        },
    )
    order_id = order_res.json()["id"]

    assign_res = client.post(
        f"/orders/{order_id}/auto-assign",
        json={"pickup_lat": 23.2313, "pickup_lng": 77.4326},
    )
    assert assign_res.status_code == 200
    data = assign_res.json()
    assert data["rider_id"] == near_rider_id
    assert data["rider_name"] == "Amit"
    assert data["status"] == "ASSIGNED"


def test_invalid_status_transition_blocked():
    client.post(
        "/riders/",
        json={
            "name": "Amit",
            "phone": "9999999903",
            "current_lat": 23.2350,
            "current_lng": 77.4340,
        },
    )
    order_id = client.post(
        "/orders/",
        json={
            "customer_name": "Test User",
            "pickup_address": "A",
            "drop_address": "B",
        },
    ).json()["id"]

    # Direct DELIVERED from CREATED should fail
    bad_res = client.patch(f"/orders/{order_id}/status", json={"status": "DELIVERED"})
    assert bad_res.status_code == 400

    # Assign -> PICKED_UP -> DELIVERED should succeed
    client.post(
        f"/orders/{order_id}/auto-assign",
        json={"pickup_lat": 23.2313, "pickup_lng": 77.4326},
    )
    assert (
        client.patch(f"/orders/{order_id}/status", json={"status": "PICKED_UP"}).status_code
        == 200
    )
    assert (
        client.patch(f"/orders/{order_id}/status", json={"status": "DELIVERED"}).status_code
        == 200
    )


def test_auto_assign_no_available_rider():
    order_id = client.post(
        "/orders/",
        json={
            "customer_name": "Solo User",
            "pickup_address": "X",
            "drop_address": "Y",
        },
    ).json()["id"]

    res = client.post(
        f"/orders/{order_id}/auto-assign",
        json={"pickup_lat": 23.2313, "pickup_lng": 77.4326},
    )
    assert res.status_code == 404