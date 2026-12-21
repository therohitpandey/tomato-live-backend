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
