# EyeROV Equipment Tracker

A full-stack web application for tracking underwater robotics equipment and syncing status changes across all open operator browser tabs in real time via WebSockets.

Built as a take-home assignment for the EyeROV R&D team using **FastAPI**, **SQLAlchemy / SQLite**, **native WebSockets**, **JWT authentication**, and **Docker Compose**.

---

## Features

- **CRUD Inventory Management:** Add, list, update status, and delete equipment records (`name`, `type`, `status`, `updated_at`) through a REST API backed by SQLite.
- **Real-Time Multi-Tab Sync:** Every create, status update, or delete broadcasts a JSON event through a WebSocket `ConnectionManager` so all open tabs stay synchronized without refreshing.
- **Operator Authentication (Bonus):** Write operations (`POST`, `PATCH`, `DELETE`) are protected with JWT Bearer tokens and `bcrypt`-hashed passwords. Read access and live WebSocket viewing work immediately for evaluation.
- **Dockerized Setup (Bonus):** Runs with a single `docker compose up --build` command with persistent SQLite storage mounted at `./data`.
- **Interactive API Docs:** Auto-generated Swagger UI available at `/docs`.

---

## Architecture

```

+-----------------------------------+       +-----------------------------------+
|  Browser Tab 1 (Operator UI)      |       |  Browser Tab 2 (Viewer / Op UI)   |
|  HTML + Tailwind + Vanilla JS     |       |  HTML + Tailwind + Vanilla JS     |
+--------+-----------------+--------+       +-----------------+-----------------+
         | REST (Fetch)    | WebSocket                        | WebSocket
         | Bearer JWT      | /ws/equipment                    | /ws/equipment
         v                 v                                  v
+-------------------------------------------------------------------------------+
|                     FastAPI Application (Uvicorn :8000)                       |
|                                                                               |
|  [auth.py]       OAuth2 + JWT token issuance & bcrypt verification            |
|  [main.py]       /api/equipment CRUD routes + static frontend serving         |
|  [ws_manager.py] ConnectionManager (tracks clients & broadcasts JSON events)  |
|  [schemas.py]    Pydantic validation & response serialization                 |
+---------------------------------------+---------------------------------------+
                                        |
                                        v
                        +-------------------------------+
                        |  SQLAlchemy ORM + SQLite DB   |
                        |  ./data/equipment.db          |
                        |  Tables: equipment, users     |
                        +-------------------------------+
```

**How live sync works:**
1. A client sends a `POST`, `PATCH`, or `DELETE` request with a valid JWT token.
2. FastAPI validates the payload, writes the change to SQLite, and commits the transaction.
3. The backend broadcasts an event (`created`, `updated`, or `deleted`) to every connected WebSocket client.
4. All open tabs update their in-memory state and re-render the table immediately.

---

## Project Structure

```

eyerov-equipment-tracker/
├── backend/
│   ├── __init__.py
│   ├── auth.py          # Password hashing, JWT creation & dependency guard
│   ├── database.py      # SQLAlchemy engine, session factory & Base
│   ├── main.py          # FastAPI app, seed data, REST & WebSocket routes
│   ├── models.py        # Equipment & User database models
│   ├── schemas.py       # Pydantic request/response schemas
│   └── ws_manager.py    # WebSocket ConnectionManager for live broadcasts
├── frontend/
│   ├── index.html       # Single-page operator dashboard & login modal
│   └── app.js           # REST API calls, auth state & WebSocket listener
├── data/                # Persisted SQLite database (gitignored)
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md

```

---

## Quick Start (Docker — Recommended)

Ensure **Docker Desktop** is running, then run:

    git clone https://github.com/harshkumar3008/eyerov-equipment-tracker.git
    cd eyerov-equipment-tracker
    docker compose up --build

- **Web App:** `http://localhost:8000`
- **Swagger UI:** `http://localhost:8000/docs`

To stop the container:

    docker compose down

---

## Local Setup (Without Docker)

    python -m venv .venv
    # Windows PowerShell:
    .\.venv\Scripts\Activate.ps1
    # Linux / macOS:
    # source .venv/bin/activate

    pip install -r requirements.txt
    uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

---

## Default Demo Credentials

On first startup, the app automatically seeds a default operator account and four sample robotics items:

- **Username:** `operator`
- **Password:** `eyerov123`

Click **Operator Login** in the top-right corner of the UI to sign in before adding, changing status, or deleting items.

---

## API Reference

| Method | Endpoint | Auth Required | Description |
|--------|----------|---------------|-------------|
| `POST` | `/api/auth/login` | No | Form-encoded login (`username`, `password`) returning a JWT Bearer token |
| `GET` | `/api/equipment` | No | List all equipment ordered by ID |
| `POST` | `/api/equipment` | Yes | Create a new equipment item and broadcast `created` event |
| `PATCH` | `/api/equipment/{id}` | Yes | Update item fields (e.g. `status`) and broadcast `updated` event |
| `DELETE` | `/api/equipment/{id}` | Yes | Delete an item and broadcast `deleted` event |
| `WS` | `/ws/equipment` | No | WebSocket stream receiving live JSON updates |

### Allowed Status Values
`Available` · `Deployed` · `Maintenance` · `Faulty`

### Sample WebSocket Payloads

    { "event": "created", "item": { "id": 5, "name": "TUNA-02 ROV", "type": "ROV", "status": "Available", "updated_at": "2026-12-23T10:40:14.103451" } }
    { "event": "updated", "item": { "id": 5, "name": "TUNA-02 ROV", "type": "ROV", "status": "Deployed", "updated_at": "2026-12-23T10:41:02.512004" } }
    { "event": "deleted", "item_id": 5 }

---

## Environment Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `DATABASE_URL` | `sqlite:///./data/equipment.db` | SQLAlchemy connection string |
| `SECRET_KEY` | `eyerov-dev-secret-change-in-prod` | Signing key for JWT tokens |

---

## Verifying Real-Time Sync

1. Open `http://localhost:8000` in **two browser tabs** side by side.
2. Confirm both show the green **Live Sync Connected** indicator.
3. Log in on Tab 1 (`operator` / `eyerov123`).
4. Add an item, change its status dropdown, or delete it in Tab 1—Tab 2 updates immediately without a page reload.

---

## Author

**Harsh Kumar** — [GitHub (@harshkumar3008)](https://github.com/harshkumar3008)
