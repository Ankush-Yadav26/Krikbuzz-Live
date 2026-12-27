# Krikbuzz Live — Architecture

This document describes the system architecture, data model, real-time delivery flow, and key engineering trade-offs behind **Krikbuzz Live**.

---

## 1. System Architecture Diagram

```mermaid
flowchart LR
    Fan["Fan Browser\n(React + Vite + Tailwind)"]
    Admin["Admin Console\n(Role-Guarded React UI)"]
    Proxy["Vite Dev Proxy / TLS Edge\n(HTTPS + WSS)"]
    API["FastAPI Backend\n(REST + Native WebSockets)"]
    Sim["Asyncio Ball Simulator\n(3s continuous loop)"]
    WS["ConnectionManager\n(Replay Buffer + Fan-Out)"]
    DB[("PostgreSQL\n(SQLAlchemy + Alembic)")]
    Groq["Groq API\n(qwen/qwen3.8-27b)"]

    Fan -->|HTTPS REST / Axios| Proxy
    Fan -->|WSS /ws?matchId&since| Proxy
    Admin -->|HTTPS REST + Admin JWT| Proxy
    Proxy --> API

    API --> DB
    API --> WS
    API -->|Moderation & Ask the Match| Groq

    Sim -->|Transactional Ball Insert\nSELECT ... FOR UPDATE| DB
    Sim -->|Immediate Broadcast\nnon-blocking| WS
    Sim -.->|Fire-and-forget\nAsync Commentary| Groq
    Groq -.->|Persist commentary\n+ WS broadcast| WS
```

### Runtime Boundaries
- **Frontend (`frontend/`)**: Pure client-side SPA communicating exclusively with the backend via Axios (`/api/*`) and native browser `WebSocket` (`/ws?matchId=<id>&since=<seq>`). No Groq credentials or role trust ever live in the browser.
- **Backend (`backend/app/`)**: Single FastAPI application managing REST APIs, JWT/bcrypt authentication, role-based access control (`fan` / `admin`), background ball simulation, WebSocket replay/fan-out, and all Groq API calls.
- **Database (`PostgreSQL`)**: Single source of truth for users, matches, deliveries, innings summaries, predictions, moderated chats, and AI audit logs. Scores are always derived from recorded `balls`.

---

## 2. Real-Time WebSocket Replay-to-Live Handoff

A common real-time bug is losing or duplicating events in the window between querying missed events from the database and subscribing to live broadcasts. `ConnectionManager` (`backend/app/websocket/manager.py`) eliminates this race condition:

```mermaid
sequenceDiagram
    participant C as Client (Reconnecting at seq=10)
    participant WS as ConnectionManager
    participant DB as PostgreSQL
    participant S as Ball Simulator

    C->>WS: Connect /ws?matchId=demo&since=10
    WS->>WS: Register ClientSubscription (replaying=true, last_ball_seq=10)
    WS->>DB: SELECT * FROM balls WHERE match_id='demo' AND seq > 10 ORDER BY seq ASC
    par Concurrent Live Ball
        S->>DB: Insert seq=13 & commit
        S->>WS: broadcast(seq=13)
        WS->>WS: Buffer seq=13 in sub.pending_messages (since replaying=true)
    end
    DB-->>WS: Returns [seq=11, seq=12]
    WS-->>C: Send seq=11, seq=12 (last_ball_seq=12)
    WS->>WS: Lock, flush pending_messages [seq=13] where seq > 12
    WS-->>C: Send seq=13 (last_ball_seq=13)
    WS->>WS: Atomically set replaying=false
    Note over C,WS: Client is now live with zero missed or duplicated balls
```

---

## 3. Data Model

```mermaid
erDiagram
    USERS ||--o{ PREDICTIONS : submits
    USERS ||--o{ CHATS : sends
    MATCHES ||--o{ BALLS : records
    MATCHES ||--o{ INNINGS_SUMMARIES : summarizes
    MATCHES ||--o{ PREDICTIONS : tracks
    MATCHES ||--o{ CHATS : hosts
    MATCHES ||--o{ AI_LOGS : logs

    USERS {
        int id PK
        string name
        string email UK
        string password_hash
        string role "fan | admin"
        timestamptz created_at
    }

    MATCHES {
        string id PK "e.g. demo"
        string match_name
        string team_a
        string team_b
        int total_overs
        string status "live | completed"
        int current_innings
        int cycle_start_innings
        string batting_team
        string bowling_team
        int target "nullable"
        string result_text "nullable"
        string venue
        timestamptz created_at
        timestamptz updated_at
    }

    BALLS {
        int id PK
        string match_id FK
        int seq "strictly increasing per match"
        int innings
        int over_number
        int ball_number
        string batsman
        string bowler
        int runs
        int extras
        string extra_type "wide|no_ball|bye|leg_bye|null"
        bool is_wicket
        string dismissal_type "nullable"
        string dismissed_batsman "nullable"
        bool is_legal_delivery
        int total_runs
        text commentary "nullable"
        string commentary_status "pending|generated|failed|unavailable"
        timestamptz created_at
    }

    INNINGS_SUMMARIES {
        int id PK
        string match_id FK
        int innings
        string batting_team
        string bowling_team
        int runs
        int wickets
        int legal_balls
        int extras
        string status "live | completed"
        timestamptz updated_at
    }

    PREDICTIONS {
        int id PK
        int user_id FK
        string match_id FK
        int innings
        int over_number
        string bucket "0-5 | 6-10 | 11+"
        int points "nullable (10|3|0)"
        int actual_runs "nullable"
        string actual_bucket "nullable"
        bool is_scored
        timestamptz created_at
    }

    CHATS {
        int id PK
        int user_id FK
        string match_id FK
        text text
        string moderation_status "approved|blocked|error"
        string moderation_reason "nullable"
        timestamptz created_at
    }

    AI_LOGS {
        int id PK
        string match_id FK "nullable"
        string feature "commentary|moderation|ask"
        string status "success|error|unconfigured"
        int latency_ms
        string detail "nullable"
        timestamptz created_at
    }
```

### Critical Constraints & Indexes
- `balls`: `UNIQUE (match_id, seq)` and index `(match_id, innings, over_number)` guarantee gap-free replay ordering and fast over scoring.
- `predictions`: `UNIQUE (user_id, match_id, innings, over_number)` enforces one immutable prediction per fan per over at the database level (in addition to backend `409` checks).
- `innings_summaries`: `UNIQUE (match_id, innings)` keeps innings snapshots unique and fast to query.
- `chats`: index `(match_id, created_at)` and `moderation_status` support fast approved chat history and admin audit filtering.
- `users`: unique index on normalized `email` plus `role` index.
- All match scorecards, strike rates, economies, run rates, and Ask the Match facts are computed strictly from persisted `balls` — admins can only update display metadata (`match_name`, `team_a`, `team_b`, `venue`, `total_overs`), never scores or wickets.

---

## 4. Key Architectural Decisions & Trade-Offs

| Decision | Choice Made | Alternative Considered | Trade-Off & Rationale |
| :--- | :--- | :--- | :--- |
| **Real-Time Transport** | Native FastAPI WebSockets + custom `ConnectionManager` | Socket.IO | Lighter protocol, zero extra client/server dependency, explicit sequence-based replay control; requires implementing reconnect backoff and replay handoff manually (handled in `useLiveMatch.js` and `manager.py`). |
| **Ball Sequencing & Loop** | `SELECT ... FOR UPDATE` on `matches` row + strictly increasing `seq` & `innings` | Resetting match rows on loop | Preserves continuous `seq` so reconnecting clients never collide with old sequence numbers; requires `cycle_start_innings` to show only the current game's scorecard cleanly. |
| **AI Commentary Latency** | Fire-and-forget `asyncio.create_task()` after DB commit & WS broadcast | Awaiting Groq before broadcasting | Ensures every ball hits clients in ~50–60ms regardless of Groq latency or `429` limits; commentary arrives shortly afterward as a separate `type: "commentary"` WS event. |
| **Chat Moderation Failure Policy** | **Fail-closed** (`HTTP 503` if Groq errors/unconfigured) | Fail-open (publish unmoderated) | Prevents abusive content from slipping through during an AI outage; trades temporary chat unavailability under Groq rate limits for guaranteed moderation integrity. |
| **Ask the Match Grounding** | Backend builds verified JSON stats snapshot from PostgreSQL before prompting Groq | Direct LLM Q&A / RAG | Prevents hallucinated scores or player names and enables clean refusal of unsupported questions; limited to data stored for the current match cycle. |
| **Rate Limiting & Fan-Out** | In-memory `SlidingWindowRateLimiter` & local WS connection sets | Redis-backed limiter + Pub/Sub | Zero extra infrastructure for single-instance deployment; does not share state across multiple backend workers/replicas. |
| **Admin Authorization** | Env-var / `seed.py` admin creation, forced `role="fan"` on signup | Admin toggle on signup form | Eliminates privilege escalation vulnerabilities; requires CLI/env configuration for initial admin setup. |
| **Database Portability** | SQLAlchemy 2.0 + Alembic with PostgreSQL in runtime & SQLite temp DB in unit tests | PostgreSQL-only test container | Enables fast isolated CI/local `pytest` runs (`<4s`) without mutating live DB data; requires care with dialect-specific features (e.g., `with_for_update()` gated off for SQLite). |

---

## 5. Known Operational Constraints & Scaling to 100,000 Concurrent Fans

### Current Single-Instance Limits
- **Groq Free-Tier Quota**: The 3-second simulator emits 20 deliveries/minute, which can hit free-tier request/token limits (`HTTP 429`). Core scoring, WebSockets, predictions, and auth remain unaffected; commentary skips gracefully and moderation fails closed (`503`).
- **Single-Worker Memory**: Active WebSocket subscriptions and chat rate-limit windows live inside one Uvicorn worker process.

### Path to 100,000 Concurrent Fans
1. **Horizontal WebSocket Fan-Out**: Add Redis Pub/Sub inside `ConnectionManager.broadcast()` so stateless FastAPI workers fan out events to their locally connected sockets.
2. **Load Balancing & OS Limits**: Place multiple Uvicorn workers behind Envoy/NGINX/ALB with WebSocket upgrade support, tuned `ulimit -n` file descriptors, and heartbeat keepalives.
3. **Read Scaling & Caching**: Route `/scorecard`, `/balls?since=`, and `/leaderboard` reads to PostgreSQL read replicas and cache hot replay windows (e.g., last 200 balls) in Redis.
4. **Singleton Simulator Worker**: Isolate the ball simulator in a single leader-elected process (PostgreSQL advisory lock) so scaling API replicas never spawns duplicate simulators.
5. **Distributed Rate Limiting & AI Queue**: Move the sliding-window chat limiter to Redis (Lua script) and offload Groq commentary to a rate-limit-aware background queue (e.g., Celery/ARQ) with backoff.
