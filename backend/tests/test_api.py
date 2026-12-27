import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

# Use isolated temp SQLite database for automated unit/integration tests
_tmp_db_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db_file.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db_file.name}"
os.environ["SIMULATOR_AUTO_START"] = "false"
os.environ["ADMIN_EMAIL"] = "admin@krikbuzz.live"
os.environ["ADMIN_PASSWORD"] = "AdminPass123!"
os.environ["ADMIN_NAME"] = "Test Admin"
os.environ["JWT_SECRET"] = "test-secret-key-for-krikbuzz-live-32-chars!"
os.environ["GROQ_API_KEY"] = "test-groq-key-mocked"

from app.core.security import hash_password  # noqa: E402
from app.database.init_db import init_database_state  # noqa: E402
from app.database.session import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.models import Ball, Match, Prediction, User  # noqa: E402
from app.services.chat_service import chat_rate_limiter  # noqa: E402
from app.services.cricket import score_prediction_bucket  # noqa: E402
from app.services.prediction_service import score_predictions_for_over  # noqa: E402
from app.simulator.engine import simulator_engine  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        init_database_state(db)
    finally:
        db.close()
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    try:
        os.unlink(_tmp_db_file.name)
    except OSError:
        pass


@pytest.fixture
def client():
    with TestClient(app) as tc:
        yield tc


def _signup_and_token(client: TestClient, email: str, name: str = "Cricket Fan", password: str = "password123") -> tuple[str, dict]:
    resp = client.post(
        "/api/auth/signup",
        json={"email": email, "password": password, "name": name},
    )
    if resp.status_code == 409:
        resp = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
    assert resp.status_code in (200, 201), resp.text
    data = resp.json()
    return data["token"], data["user"]


def _login_admin(client: TestClient) -> str:
    resp = client.post(
        "/api/auth/login",
        json={"email": "admin@krikbuzz.live", "password": "AdminPass123!"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["user"]["role"] == "admin"
    return data["token"]


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_auth_signup_login_me_and_role_safety(client):
    token, user = _signup_and_token(client, "fan1@example.com", "Fan One")
    assert user["role"] == "fan"
    assert user["email"] == "fan1@example.com"

    # Attempt duplicate email
    dup = client.post(
        "/api/auth/signup",
        json={"email": "fan1@example.com", "password": "password123", "name": "Dup Fan"},
    )
    assert dup.status_code == 409

    # Attempt wrong password
    bad = client.post(
        "/api/auth/login",
        json={"email": "fan1@example.com", "password": "wrongpassword"},
    )
    assert bad.status_code == 401

    # /api/auth/me with valid token
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "fan1@example.com"

    # /api/auth/me without token
    unauth = client.get("/api/auth/me")
    assert unauth.status_code == 401

    # /api/auth/me with bogus token
    bad_tok = client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert bad_tok.status_code == 401


def test_matches_and_admin_rbac(client):
    matches_resp = client.get("/api/matches")
    assert matches_resp.status_code == 200
    ids = [m["id"] for m in matches_resp.json()["matches"]]
    assert "demo" in ids

    fan_token, _ = _signup_and_token(client, "fan_rbac@example.com", "RBAC Fan")
    admin_token = _login_admin(client)

    # Fan MUST receive 403 on admin-only simulate and admin stats
    sim_fan = client.post(
        "/api/matches/demo/simulate",
        headers={"Authorization": f"Bearer {fan_token}"},
    )
    assert sim_fan.status_code == 403

    stats_fan = client.get(
        "/api/admin/stats",
        headers={"Authorization": f"Bearer {fan_token}"},
    )
    assert stats_fan.status_code == 403

    # Admin succeeds on stats
    stats_admin = client.get(
        "/api/admin/stats",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert stats_admin.status_code == 200
    assert stats_admin.json()["users"]["total"] >= 2


def test_ball_generation_sequence_and_replay(client):
    admin_token = _login_admin(client)
    headers = {"Authorization": f"Bearer {admin_token}"}

    # Generate 8 balls deterministically via step
    with patch("app.simulator.engine.generate_ball_commentary", new_callable=AsyncMock):
        for _ in range(8):
            r = client.post("/api/matches/demo/simulate", json={"action": "step"}, headers=headers)
            assert r.status_code == 200, r.text

    all_balls = client.get("/api/matches/demo/balls?since=0").json()["balls"]
    assert len(all_balls) >= 8
    seqs = [b["seq"] for b in all_balls]
    assert seqs == sorted(seqs)
    assert len(seqs) == len(set(seqs))

    # Replay since seq=5 returns only seq > 5 ascending
    replay = client.get("/api/matches/demo/balls?since=5").json()["balls"]
    assert [b["seq"] for b in replay] == [s for s in seqs if s > 5]


def test_websocket_replay_and_live_delivery(client):
    admin_token = _login_admin(client)
    headers = {"Authorization": f"Bearer {admin_token}"}

    # Ensure at least 10 balls exist
    current_balls = client.get("/api/matches/demo/balls?since=0").json()["balls"]
    with patch("app.simulator.engine.generate_ball_commentary", new_callable=AsyncMock):
        while len(current_balls) < 10:
            r = client.post("/api/matches/demo/simulate", json={"action": "step"}, headers=headers)
            assert r.status_code == 200
            current_balls = client.get("/api/matches/demo/balls?since=0").json()["balls"]

    last_seq = current_balls[-1]["seq"]
    reconnect_from = last_seq - 4

    with client.websocket_connect(f"/ws?matchId=demo&since={reconnect_from}") as ws:
        replayed = []
        for _ in range(4):
            msg = ws.receive_json()
            assert msg["type"] == "ball"
            replayed.append(msg["seq"])
        assert replayed == list(range(reconnect_from + 1, last_seq + 1))

        # Now generate one new live ball and verify instant WebSocket receipt
        with patch("app.simulator.engine.generate_ball_commentary", new_callable=AsyncMock):
            step_r = client.post("/api/matches/demo/simulate", json={"action": "step"}, headers=headers)
            assert step_r.status_code == 200
        live_msg = ws.receive_json()
        assert live_msg["type"] == "ball"
        assert live_msg["seq"] == last_seq + 1


def test_websocket_invalid_match_rejected(client):
    with pytest.raises(Exception):
        with client.websocket_connect("/ws?matchId=nonexistent-match-xyz&since=0") as ws:
            ws.receive_text()


def test_predictions_locking_duplicates_scoring_and_leaderboard(client):
    # Test pure bucket scoring rules first
    assert score_prediction_bucket("0-5", 3) == (10, "0-5")
    assert score_prediction_bucket("6-10", 3) == (3, "0-5")
    assert score_prediction_bucket("11+", 3) == (0, "0-5")
    assert score_prediction_bucket("6-10", 8) == (10, "6-10")
    assert score_prediction_bucket("11+", 14) == (10, "11+")
    assert score_prediction_bucket("6-10", 14) == (3, "11+")
    assert score_prediction_bucket("0-5", 14) == (0, "11+")

    fan_a_tok, _ = _signup_and_token(client, "pred_a@example.com", "Predictor A")
    fan_b_tok, _ = _signup_and_token(client, "pred_b@example.com", "Predictor B")

    # Over 1 has already started from previous test -> must be locked (409)
    locked = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over": 1, "bucket": "6-10"},
        headers={"Authorization": f"Bearer {fan_a_tok}"},
    )
    assert locked.status_code == 409

    # Future over 15 is open
    p1 = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over": 15, "bucket": "6-10"},
        headers={"Authorization": f"Bearer {fan_a_tok}"},
    )
    assert p1.status_code == 201, p1.text

    # Duplicate submission for same over must be rejected (409)
    dup = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over": 15, "bucket": "11+"},
        headers={"Authorization": f"Bearer {fan_a_tok}"},
    )
    assert dup.status_code == 409

    # Fan B predicts 0-5 for over 15
    p2 = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over": 15, "bucket": "0-5"},
        headers={"Authorization": f"Bearer {fan_b_tok}"},
    )
    assert p2.status_code == 201

    # Simulate over 15 having exactly 8 runs total in DB and score it
    db = SessionLocal()
    try:
        max_seq = max(b.seq for b in db.query(Ball).filter(Ball.match_id == "demo").all())
        db.add(
            Ball(
                match_id="demo",
                seq=max_seq + 100,
                innings=1,
                over_number=15,
                ball_number=1,
                batsman="R. Sharma",
                bowler="P. Cummins",
                runs=4,
                extras=0,
                is_wicket=False,
                is_legal_delivery=True,
                total_runs=4,
                commentary_status="unavailable",
            )
        )
        db.add(
            Ball(
                match_id="demo",
                seq=max_seq + 101,
                innings=1,
                over_number=15,
                ball_number=2,
                batsman="R. Sharma",
                bowler="P. Cummins",
                runs=4,
                extras=0,
                is_wicket=False,
                is_legal_delivery=True,
                total_runs=4,
                commentary_status="unavailable",
            )
        )
        db.commit()
        scored = score_predictions_for_over(db, "demo", 1, 15)
        assert scored == 2
    finally:
        db.close()

    lb = client.get("/api/matches/demo/leaderboard").json()["leaderboard"]
    assert len(lb) >= 2
    # Fan A got exact bucket 6-10 (10 pts), Fan B got adjacent 0-5 (3 pts)
    assert lb[0]["name"] == "Predictor A"
    assert lb[0]["points"] == 10
    assert lb[1]["name"] == "Predictor B"
    assert lb[1]["points"] == 3


def test_chat_moderation_and_rate_limiting(client):
    asyncio.run(chat_rate_limiter.reset())
    tok, _ = _signup_and_token(client, "chatter@example.com", "Chatter Fan")
    headers = {"Authorization": f"Bearer {tok}"}

    # Approved message
    with patch(
        "app.ai.moderation.chat_completion",
        new_callable=AsyncMock,
        return_value=json.dumps({"allowed": True, "reason": "Friendly cricket cheer"}),
    ):
        ok = client.post("/api/matches/demo/chat", json={"text": "What a match!"}, headers=headers)
        assert ok.status_code == 201, ok.text

    # Abusive message MUST return HTTP 422
    with patch(
        "app.ai.moderation.chat_completion",
        new_callable=AsyncMock,
        return_value=json.dumps({"allowed": False, "reason": "Abusive language"}),
    ):
        blocked = client.post("/api/matches/demo/chat", json={"text": "you terrible idiot"}, headers=headers)
        assert blocked.status_code == 422

    # Send 3 more approved messages to hit the 5-per-10s limit (we already sent 2)
    with patch(
        "app.ai.moderation.chat_completion",
        new_callable=AsyncMock,
        return_value=json.dumps({"allowed": True, "reason": "Safe"}),
    ):
        for i in range(3):
            r = client.post("/api/matches/demo/chat", json={"text": f"Go team {i}!"}, headers=headers)
            assert r.status_code == 201
        # 6th message within 10s MUST be rate-limited (429)
        rl = client.post("/api/matches/demo/chat", json={"text": "Too fast!"}, headers=headers)
        assert rl.status_code == 429

    # Verify approved chat history excludes blocked message
    history = client.get("/api/matches/demo/chat").json()["messages"]
    texts = [m["text"] for m in history]
    assert "What a match!" in texts
    assert "you terrible idiot" not in texts


def test_chat_moderation_fails_closed_when_groq_unavailable(client):
    from app.ai.groq_client import GroqUnavailableError

    asyncio.run(chat_rate_limiter.reset())
    tok, _ = _signup_and_token(client, "chatter2@example.com", "Chatter Two")
    with patch(
        "app.ai.moderation.chat_completion",
        new_callable=AsyncMock,
        side_effect=GroqUnavailableError("timeout"),
    ):
        resp = client.post(
            "/api/matches/demo/chat",
            json={"text": "Hello while Groq is down"},
            headers={"Authorization": f"Bearer {tok}"},
        )
        assert resp.status_code == 503


def test_ask_the_match_grounding(client):
    captured = {}

    async def fake_completion(messages, **_kwargs):
        captured["messages"] = messages
        return "Based on the match data, R. Sharma is currently batting."

    with patch("app.ai.ask_match.chat_completion", side_effect=fake_completion):
        resp = client.post("/api/matches/demo/ask", json={"question": "Who is the top scorer?"})
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert "answer" in body
        assert body["grounded"] is True

    # Ensure verified DB facts JSON was passed in prompt
    user_msg = captured["messages"][1]["content"]
    assert "Verified match data from database:" in user_msg
    assert "India XI" in user_msg


def test_simulator_start_stop_idempotent(client):
    admin_token = _login_admin(client)
    headers = {"Authorization": f"Bearer {admin_token}"}

    with patch("app.simulator.engine.generate_ball_commentary", new_callable=AsyncMock):
        start1 = client.post("/api/matches/demo/simulate", json={"action": "start"}, headers=headers)
        assert start1.status_code == 200
        assert start1.json()["running"] is True

        start2 = client.post("/api/matches/demo/simulate", json={"action": "start"}, headers=headers)
        assert start2.status_code == 200
        assert start2.json()["running"] is True
        assert "already running" in start2.json()["message"].lower()

        stop = client.post("/api/matches/demo/simulate", json={"action": "stop"}, headers=headers)
        assert stop.status_code == 200
        assert stop.json()["running"] is False
