# Tomato Live — Architecture & Design

## 1. System Overview & Diagram

```text
+-------------------+         REST API (HTTP)         +-------------------------+
|                   | ------------------------------> |                         |
|  Client / Rider   |                                 |     FastAPI Backend     |
|  / Swagger UI     | <------------------------------ |  (orders, riders, ws)   |
|                   |     WebSocket (Live Events)     |                         |
+-------------------+                                 +------------+------------+
                                                                   |
                                                      +------------+------------+
                                                      |                         |
                                            +---------v---------+     +---------v---------+
                                            |   SQLite Database |     |  In-Memory WS     |
                                            |   (SQLAlchemy)    |     |  Connection Mgr   |
                                            +-------------------+     +-------------------+

```

## 2. Data Model

### Riders
* `id`: Primary Key
* `name`: Rider name
* `status`: Availability state (`AVAILABLE` / `BUSY`)
* `current_lat`, `current_lng`: Latest GPS coordinates

### Orders
* `id`: Primary Key
* `customer_name`: Customer identifier
* `pickup_address`, `drop_address`: Order addresses
* `status`: Strict lifecycle state (`PENDING` → `ASSIGNED` → `PICKED_UP` → `DELIVERED` / `CANCELLED`)
* `rider_id`: Foreign Key referencing assigned Rider (nullable)

## 3. Core Flows

1. **Auto-Dispatch (Haversine):** When `POST /orders/{order_id}/auto-assign` is called, the backend filters `AVAILABLE` riders, computes great-circle distance from pickup coordinates using the Haversine formula, and assigns the nearest rider while updating rider status inside a transaction.
2. **Real-Time Tracking (WebSockets):** Clients connect to `WS /ws/orders/{order_id}`. On assignment, rider location update (`PATCH /riders/{rider_id}/location`), or status change (`PATCH /orders/{order_id}/status`), the WebSocket manager pushes live JSON updates to subscribed clients.

## 4. Key Trade-offs & Production Scaling

* **SQLite vs PostgreSQL:** SQLite keeps local setup and free-tier deployment simple with zero external infra. At production scale, migrating to **PostgreSQL** enables true row-level locking (`SELECT ... FOR UPDATE`) to prevent double-booking race conditions across concurrent dispatch requests.
* **In-Memory WebSocket Manager vs Redis Pub/Sub:** The in-memory dictionary works cleanly for a single FastAPI worker. Scaling to multiple workers/instances would require **Redis Pub/Sub** so every worker broadcasts events to connected clients consistently.
* **Haversine vs Road Routing:** Haversine provides fast, zero-cost straight-line spherical distance with no external API limits. Real-world ETAs can later integrate a routing engine (e.g., OSRM or Google Directions API) for traffic-aware road distance.
