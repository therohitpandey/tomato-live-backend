# Tomato Live — Order Dispatch & Live Tracking Backend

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
