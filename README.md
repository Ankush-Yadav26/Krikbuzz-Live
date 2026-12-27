# Krikbuzz Live

A real-time, full-stack cricket match centre built with **React + Vite + Tailwind CSS**, **FastAPI + native WebSockets**, **PostgreSQL + SQLAlchemy + Alembic**, **JWT + bcrypt RBAC**, and **Groq AI**.

Every score, delivery, prediction, leaderboard rank, chat message, and moderation log is backed by PostgreSQL — zero mock dashboards or dummy buttons.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, Vite, JavaScript, Tailwind CSS, React Router DOM, Axios, Native WebSockets, Lucide React |
| **Backend** | Python 3.13, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, asyncio, Native FastAPI WebSockets |
| **Database** | PostgreSQL |
| **Auth** | JWT (`PyJWT`), bcrypt password hashing, RBAC (`fan`, `admin`) |
| **AI** | Groq API (backend-only via `httpx`): ball commentary, Ask the Match Q&A, chat moderation |
| **Testing** | Pytest, Vitest + React Testing Library, Postman collection, 50-client WS load tester |

---

## Architecture

```
krikbuzz-live/
├── backend/
│   ├── app/
│   │   ├── ai/          # Groq client, async commentary, chat moderation, Ask the Match
│   │   ├── api/         # FastAPI routers (health, auth, matches, predictions, chat, ask, simulator, admin, ws)
│   │   ├── core/        # Settings, JWT/bcrypt security, RBAC deps, sliding-window rate limiter
│   │   ├── database/    # SQLAlchemy engine, SessionLocal, demo/admin seeding
│   │   ├── models/      # User, Match, Ball, InningsSummary, Prediction, Chat, AILog
│   │   ├── schemas/     # Pydantic request/response contracts
│   │   ├── services/    # Cricket scoring engine, scorecard builder, predictions, chat
│   │   ├── simulator/   # Asyncio background ball simulator (demo loops forever, 3s interval)
│   │   ├── websocket/   # Race-condition-free ConnectionManager with replay-to-live handoff
│   │   └── main.py      # App factory, CORS, lifespan auto-start
│   ├── alembic/         # Migrations (0001_initial_schema.py)
│   ├── tests/           # Pytest integration suite + ws_load_test.py
│   ├── seed.py          # Secure CLI admin & demo match seed script
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/  # Navbar, ScoreboardHeader, ScorecardTables, BallFeed, PredictionPanel, LeaderboardPanel, FanChatPanel, AskMatchPanel, etc.
│   │   ├── context/     # AuthContext, ToastContext
│   │   ├── hooks/       # useLiveMatch (native WS + auto-reconnect + since replay)
│   │   ├── layouts/     # AppLayout
│   │   ├── pages/       # Landing, Login, Signup, Dashboard, MatchCentre, AdminDashboard
│   │   ├── services/    # Axios API wrapper + WS URL builder
│   │   ├── utils/       # Team initials, colors, cricket formatting
│   │   └── test/        # Vitest + React Testing Library tests
│   └── package.json
├── postman/
│   └── Krikbuzz_Live.postman_collection.json
└── .env.example
```

---

## Core Features

1. **Always-Live Demo Match (`demo`)**
   - Generates one realistic T20 delivery every **3 seconds** via Python `asyncio`.
   - Handles dots, 1/2/3/4/6 runs, wickets (`bowled`, `caught`, `lbw`, `run_out`, `stumped`), wides, no-balls, byes, and leg-byes.
   - Strict cricket rules: wides/no-balls do not increment legal balls, strike rotates on odd runs and end of overs, bowlers rotate every over, innings transitions cleanly, and `demo` loops forever with strictly increasing `seq` numbers.
   - Row-level locking (`SELECT ... FOR UPDATE` on PostgreSQL) guarantees unique increasing `seq` under concurrency.

2. **Race-Condition-Free Native WebSockets**
   - Endpoint: `ws://<host>/ws?matchId=demo&since=<seq>`
   - Replays every missed ball after `since` in ascending `seq` order while buffering concurrent live broadcasts, deduplicating by `seq`, and atomically flipping to live delivery — zero missed or duplicated balls.

3. **Over Prediction System & Live Leaderboard**
   - Buckets: `0-5`, `6-10`, `11+`.
   - Enforces one prediction per user per over per innings via PostgreSQL unique constraint `(user_id, match_id, innings, over_number)` and backend validation.
   - Automatically locked once the first delivery of that over is bowled.
   - Scored automatically on over completion: **Exact = 10 pts**, **Adjacent = 3 pts**, **Miss = 0 pts**.

4. **Real-Time Fan Chat & AI Moderation**
   - Rate-limited to **5 messages per 10 seconds** per user (HTTP `429`).
   - Moderated via Groq **before** publishing; abusive/hateful/threatening messages are blocked with HTTP `422`.
   - **Fail-closed safety**: if Groq is unavailable or unconfigured, messages are rejected with HTTP `503` and logged rather than silently bypassing moderation.

5. **Ask the Match AI & Async Commentary**
   - Commentary runs as a fire-and-forget `asyncio` task after ball storage and WebSocket broadcast — never blocking delivery.
   - Ask the Match builds a verified JSON fact snapshot directly from PostgreSQL and instructs Groq to answer strictly from those facts and refuse unsupported questions.

6. **Role-Based Admin Console (`/admin`)**
   - Public signup always enforces `role="fan"`.
   - Admin accounts are seeded via `ADMIN_EMAIL` / `ADMIN_PASSWORD` env vars or `python seed.py`.
   - Admin monitors users, active WebSockets, simulator health, moderation logs, predictions, and manages match metadata — **never** manual score overrides.

---

## Setup & Local Run Instructions

### 1. Create PostgreSQL Database

```sql
CREATE DATABASE krikbuzz_live;
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` in the repository root and update your credentials:

```bash
cp .env.example .env
```

Required values:
- `DATABASE_URL=postgresql+psycopg2://postgres:<YOUR_PASSWORD>@localhost:5432/krikbuzz_live`
- `JWT_SECRET=<long-random-string>`
- `ADMIN_EMAIL=admin@krikbuzz.live`
- `ADMIN_PASSWORD=<secure-admin-password>`
- `GROQ_API_KEY=<your-groq-api-key>` (get one at https://console.groq.com/)
- `GROQ_MODEL=qwen/qwen3.8-27b`

> **Note on Groq AI**: Without `GROQ_API_KEY`, live scoring, WebSockets, auth, predictions, and leaderboard continue to work normally. AI commentary is skipped gracefully, Ask the Match returns HTTP `503`, and chat moderation fails closed with HTTP `503`. Do not claim AI features are verified until you configure a valid `GROQ_API_KEY`.

### 3. Backend Setup, Migration & Seed

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Run Alembic migrations against PostgreSQL
alembic upgrade head

# Seed initial admin user & demo match
python seed.py

# Start FastAPI server (auto-starts demo simulator on boot)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

FastAPI interactive docs: `http://localhost:8000/docs`

### 4. Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` and `/ws` directly to `http://127.0.0.1:8000`.

---

## API Contract

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Public | Returns `{"status": "ok"}` |
| `POST` | `/api/auth/signup` | Public | Register fan account (`role="fan"`) |
| `POST` | `/api/auth/login` | Public | Authenticate & return JWT |
| `GET` | `/api/auth/me` | Auth | Current user profile |
| `GET` | `/api/matches` | Public | List matches (ensures `demo` exists) |
| `GET` | `/api/matches/{id}` | Public | Match details + live score summary |
| `GET` | `/api/matches/{id}/scorecard` | Public | Full batting/bowling scorecard & feed |
| `GET` | `/api/matches/{id}/balls?since={seq}` | Public | Replay balls with `seq > since` ascending |
| `POST` | `/api/matches/{id}/predictions` | Fan/Auth | Submit over prediction (`0-5`, `6-10`, `11+`) |
| `GET` | `/api/matches/{id}/predictions/me` | Auth | Current user's predictions |
| `GET` | `/api/matches/{id}/leaderboard` | Public | Ranked prediction leaderboard |
| `GET` | `/api/matches/{id}/chat` | Public | Approved fan chat messages |
| `POST` | `/api/matches/{id}/chat` | Auth | Send chat (5/10s limit, AI mod, `422` block) |
| `POST` | `/api/matches/{id}/ask` | Public | Grounded Ask the Match Q&A |
| `POST` | `/api/matches/{id}/simulate` | **Admin** | Start/stop/step simulator (`403` for fans) |
| `GET` | `/api/admin/stats` | **Admin** | Platform telemetry & AI logs |
| `GET` | `/api/admin/users` | **Admin** | Registered users list |
| `GET` | `/api/admin/chats` | **Admin** | Full chat & moderation audit log |
| `GET` | `/api/admin/predictions` | **Admin** | All fan predictions |
| `PUT` | `/api/admin/matches/{id}` | **Admin** | Update match metadata (no scores) |
| `WS` | `/ws?matchId={id}&since={seq}` | Public | Native WebSocket replay + live stream |

---

## Testing

### Backend (Pytest)

```powershell
cd backend
.venv\Scripts\pytest.exe tests\test_api.py -v
```

### Frontend (Vitest + React Testing Library)

```powershell
cd frontend
npm test
```

### 50 Simultaneous WebSocket Clients Test

With the backend running:

```powershell
cd backend
.venv\Scripts\python.exe tests\ws_load_test.py --clients 50 --wait-balls 3
```

### Postman

Import `postman/Krikbuzz_Live.postman_collection.json`.

---

## Scaling to 100,000 Concurrent Fans

1. **Horizontal WebSocket Fan-Out**: Plug Redis Pub/Sub into `ConnectionManager.broadcast()` (`backend/app/websocket/manager.py`) so every stateless FastAPI worker receives live balls and fans out to its local sockets.
2. **Edge Broadcast / Connection Termination**: Run multiple Uvicorn/Gunicorn workers behind a WebSocket-capable load balancer (Envoy/NGINX/ALB) with tuned file descriptor limits (`ulimit -n`), keepalive tuning, and sticky-free stateless WS routing.
3. **Database Optimization**: Add PostgreSQL read replicas for `/scorecard`, `/balls?since=`, and `/leaderboard` queries; cache immutable completed-innings scorecards and recent `/balls` replay windows in Redis.
4. **Decoupled Workers**: Move the ball simulator to a dedicated singleton worker (using PostgreSQL advisory locks or leader election) and enqueue Groq AI commentary onto a background worker queue.
5. **Distributed Rate Limiting**: Swap the in-memory `SlidingWindowRateLimiter` for a Redis Lua sliding window counter shared across all API instances.
6. **Observability**: Track WebSocket fan count, publish-to-client p99 latency, DB pool saturation, and Groq API error/latency metrics via Prometheus/OpenTelemetry.

