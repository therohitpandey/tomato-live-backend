# Tomato Live — Order Dispatch & Live Tracking Backend
**Live API (Swagger Docs):** https://tomato-live-backend-eeih.onrender.com/docs
**Health Check:** https://tomato-live-backend-eeih.onrender.com/health


A real-time food delivery backend built with **FastAPI**, **SQLAlchemy (SQLite)**, and **WebSockets**. Supports rider management, order lifecycle validation, Haversine-based nearest-rider auto-dispatch, and live customer tracking.

## Tech Stack
- **Backend:** Python, FastAPI, Uvicorn
- **Database:** SQLite with SQLAlchemy ORM
- **Real-Time:** WebSockets (in-memory connection manager)
- **Validation:** Pydantic

## Project Structure
```text
app/
├── api/
│   ├── orders.py       # Order CRUD, manual & auto-assign, status transitions
│   ├── riders.py       # Rider CRUD & live location updates
│   ├── auth.py         # Authentication routes
│   ├── deps.py         # Shared dependencies
│   └── eval_hooks.py   # Evaluation hooks
├── core/
│   ├── config.py       # App configuration
│   ├── errors.py       # Error handling
│   ├── security.py     # Security utilities
│   └── ws_manager.py   # WebSocket connection manager & broadcaster
├── db/
│   ├── database.py     # SQLAlchemy engine & session setup
│   └── models.py       # Order & Rider models
└── main.py             # FastAPI app entry point & WebSocket route
```

## Key Features
- **Real-Time Tracking (`WS /ws/orders/{order_id}`):** Customers receive instant `ORDER_ASSIGNED`, `LOCATION_UPDATE`, and `STATUS_UPDATE` JSON events without polling.
- **Nearest-Rider Auto-Dispatch (`POST /orders/{order_id}/auto-assign`):** Uses the **Haversine formula** to calculate distance between pickup coordinates and all `AVAILABLE` riders with valid coordinates, assigning the closest rider atomically to prevent double-booking.
- **Strict Order State Machine:** Enforces valid transitions:
  - `CREATED` → `ASSIGNED` (via assign/auto-assign) or `CANCELLED`
  - `ASSIGNED` → `PICKED_UP` or `CANCELLED`
  - `PICKED_UP` → `DELIVERED`
  - `DELIVERED` / `CANCELLED` → terminal states (automatically frees rider back to `AVAILABLE`)

## Setup & Run Locally
```bash
# 1. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate   # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start server
uvicorn app.main:app --port 8001 --reload
```
Open Swagger UI at: `http://127.0.0.1:8001/docs`

## Main API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/riders/` | Register a new rider |
| `GET` | `/riders/` | List all riders |
| `PATCH` | `/riders/{rider_id}/location` | Update rider GPS coordinates (broadcasts live update) |
| `POST` | `/orders/` | Create a new order |
| `GET` | `/orders/` | List all orders |
| `GET` | `/orders/{order_id}` | Get order details by ID |
| `POST` | `/orders/{order_id}/assign/{rider_id}` | Manually assign an available rider |
| `POST` | `/orders/{order_id}/auto-assign` | Auto-assign nearest available rider (Haversine) |
| `PATCH` | `/orders/{order_id}/status` | Update order status with validation |
| `WS` | `/ws/orders/{order_id}` | Subscribe to live order & rider updates |

## Quick WebSocket Test (Browser Console)
```javascript
const ws = new WebSocket("ws://127.0.0.1:8001/ws/orders/2");
ws.onopen = () => console.log("CONNECTED!");
ws.onmessage = (e) => console.log("LIVE UPDATE:", JSON.parse(e.data));
```

## Scaling Notes
- **Current:** In-memory WebSocket manager + SQLite (single worker, suitable for local demo/testing).
- **Production upgrade:** Replace SQLite with **PostgreSQL** (with row-level locking) and add **Redis Pub/Sub** so WebSocket broadcasts work across multiple server workers.
## AI Usage Log

AI assistance (Gemini) was used as a coding collaborator and troubleshooting guide during development:

* **Backend Scaffolding & Core Logic:** Structured FastAPI routes, SQLAlchemy models, status lifecycle validation, and Haversine great-circle distance calculation for nearest-rider auto-dispatch.
* **Testing & Cleanup:** Wrote and verified the `pytest` suite (`4/4` passing tests) and removed unused empty placeholder files (`auth.py`, `deps.py`, `eval_hooks.py`, `security.py`).
* **Deployment Debugging:** Diagnosed the Render build failure (`pydantic-core` metadata generation error on Python 3.14) and resolved it by pinning `PYTHON_VERSION=3.12.7`.
* **Documentation:** Drafted `ARCHITECTURE.md` (system diagram, data model, and scaling trade-offs) and updated `README.md` with the live Render URL.

All code, endpoints, tests, and deployment configurations were run, verified, and reviewed locally and on Render before submission.