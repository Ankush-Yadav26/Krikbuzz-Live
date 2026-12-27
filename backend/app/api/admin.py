from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import require_admin
from app.database.session import get_db
from app.models.models import AILog, Ball, Chat, Match, Prediction, User
from app.schemas.schemas import MatchUpdateRequest, UserOut
from app.services.chat_service import serialize_chat
from app.services.match_service import serialize_match
from app.services.prediction_service import serialize_prediction
from app.simulator.engine import simulator_engine
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/stats")
async def get_admin_stats(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    total_users = db.query(func.count(User.id)).scalar() or 0
    total_fans = db.query(func.count(User.id)).filter(User.role == "fan").scalar() or 0
    total_admins = db.query(func.count(User.id)).filter(User.role == "admin").scalar() or 0
    total_balls = db.query(func.count(Ball.id)).scalar() or 0
    total_predictions = db.query(func.count(Prediction.id)).scalar() or 0
    scored_predictions = (
        db.query(func.count(Prediction.id)).filter(Prediction.is_scored.is_(True)).scalar() or 0
    )
    total_chats = db.query(func.count(Chat.id)).scalar() or 0
    approved_chats = (
        db.query(func.count(Chat.id)).filter(Chat.moderation_status == "approved").scalar() or 0
    )
    blocked_chats = (
        db.query(func.count(Chat.id)).filter(Chat.moderation_status == "blocked").scalar() or 0
    )
    error_chats = (
        db.query(func.count(Chat.id)).filter(Chat.moderation_status == "error").scalar() or 0
    )

    ai_counts = {}
    rows = db.query(AILog.feature, AILog.status, func.count(AILog.id)).group_by(AILog.feature, AILog.status).all()
    for feature, st, cnt in rows:
        ai_counts.setdefault(feature, {})[st] = int(cnt)

    recent_ai_logs = db.query(AILog).order_by(AILog.created_at.desc()).limit(25).all()

    active_ws = await ws_manager.get_total_clients()
    ws_by_match = await ws_manager.get_client_counts()

    matches = db.query(Match).order_by(Match.created_at.desc()).all()
    match_items = [
        serialize_match(db, m, simulator_running=simulator_engine.is_running(m.id))
        for m in matches
    ]

    return {
        "users": {
            "total": int(total_users),
            "fans": int(total_fans),
            "admins": int(total_admins),
        },
        "active_ws_clients": active_ws,
        "ws_by_match": ws_by_match,
        "total_deliveries": int(total_balls),
        "predictions": {
            "total": int(total_predictions),
            "scored": int(scored_predictions),
            "pending": int(total_predictions - scored_predictions),
        },
        "chats": {
            "total": int(total_chats),
            "approved": int(approved_chats),
            "blocked": int(blocked_chats),
            "error": int(error_chats),
        },
        "ai": {
            "groq_configured": settings.groq_configured,
            "model": settings.GROQ_MODEL,
            "counts": ai_counts,
            "recent_logs": [
                {
                    "id": l.id,
                    "match_id": l.match_id,
                    "feature": l.feature,
                    "status": l.status,
                    "latency_ms": l.latency_ms,
                    "detail": l.detail,
                    "created_at": l.created_at.isoformat() if l.created_at else None,
                }
                for l in recent_ai_logs
            ],
        },
        "simulator": {
            "demo_running": simulator_engine.is_running(settings.DEMO_MATCH_ID),
            "interval_seconds": settings.SIMULATOR_INTERVAL_SECONDS,
            "active_matches": simulator_engine.all_running_ids(),
        },
        "matches": match_items,
    }


@router.get("/users")
def list_users(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    users = db.query(User).order_by(User.created_at.desc()).all()
    return {"users": [UserOut.model_validate(u) for u in users]}


@router.get("/chats")
def list_all_chats(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=300),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    query = db.query(Chat, User.name, User.role).join(User, User.id == Chat.user_id)
    if status_filter:
        query = query.filter(Chat.moderation_status == status_filter)
    rows = query.order_by(Chat.created_at.desc(), Chat.id.desc()).limit(limit).all()
    return {"chats": [serialize_chat(c, name, role) for c, name, role in rows]}


@router.get("/predictions")
def list_all_predictions(
    limit: int = Query(default=100, ge=1, le=300),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    rows = (
        db.query(Prediction, User.name)
        .join(User, User.id == Prediction.user_id)
        .order_by(Prediction.created_at.desc(), Prediction.id.desc())
        .limit(limit)
        .all()
    )
    return {"predictions": [serialize_prediction(p, name) for p, name in rows]}


@router.put("/matches/{match_id}")
def update_match_info(
    match_id: str,
    payload: MatchUpdateRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """Admin can manage match metadata only — never manually edit scores, wickets, or balls."""
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")

    if payload.match_name is not None:
        match.match_name = payload.match_name.strip()
    if payload.venue is not None:
        match.venue = payload.venue.strip()
    if payload.total_overs is not None:
        match.total_overs = payload.total_overs
    if payload.team_a is not None:
        old_a = match.team_a
        new_a = payload.team_a.strip()
        match.team_a = new_a
        if match.batting_team == old_a:
            match.batting_team = new_a
        elif match.bowling_team == old_a:
            match.bowling_team = new_a
    if payload.team_b is not None:
        old_b = match.team_b
        new_b = payload.team_b.strip()
        match.team_b = new_b
        if match.batting_team == old_b:
            match.batting_team = new_b
        elif match.bowling_team == old_b:
            match.bowling_team = new_b

    db.commit()
    db.refresh(match)
    return {"match": serialize_match(db, match, simulator_running=simulator_engine.is_running(match.id))}


@router.get("/simulator/status")
def simulator_status(
    _admin: User = Depends(require_admin),
) -> dict:
    return simulator_engine.status_snapshot(settings.DEMO_MATCH_ID)

