import json
import logging

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.database.session import SessionLocal
from app.models.models import Match
from app.services.cricket import serialize_ball
from app.services.match_service import get_balls_since
from app.websocket.manager import ws_manager

logger = logging.getLogger(__name__)
router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws")
async def match_websocket(
    websocket: WebSocket,
    matchId: str = Query(..., min_length=1),
    since: int = Query(default=0, ge=0),
) -> None:
    db = SessionLocal()
    try:
        match = db.get(Match, matchId)
    finally:
        db.close()

    if match is None:
        await websocket.close(code=1008, reason="Invalid match ID")
        return

    await websocket.accept()
    sub = await ws_manager.register_for_replay(websocket, matchId, since=since)

    def _fetch_missed() -> list[dict]:
        session = SessionLocal()
        try:
            balls = get_balls_since(session, matchId, since=since)
            return [serialize_ball(b) for b in balls]
        finally:
            session.close()

    try:
        await ws_manager.replay_and_go_live(sub, _fetch_missed)

        while True:
            raw = await websocket.receive_text()
            if raw == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        logger.debug("WebSocket closed with error for match=%s: %s", matchId, exc)
    finally:
        await ws_manager.disconnect(sub)

