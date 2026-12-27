from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.init_db import ensure_demo_match
from app.database.session import get_db
from app.models.models import Match
from app.schemas.schemas import BallsResponse
from app.services.cricket import serialize_ball
from app.services.match_service import (
    build_full_scorecard,
    get_balls_since,
    serialize_match,
)
from app.simulator.engine import simulator_engine

router = APIRouter(prefix="/api/matches", tags=["Matches"])


@router.get("")
def list_matches(db: Session = Depends(get_db)) -> dict:
    ensure_demo_match(db)
    matches = db.query(Match).order_by(Match.created_at.desc()).all()
    items = [
        serialize_match(db, m, simulator_running=simulator_engine.is_running(m.id))
        for m in matches
    ]
    return {"matches": items}


@router.get("/{match_id}")
def get_match(match_id: str, db: Session = Depends(get_db)) -> dict:
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")
    return serialize_match(db, match, simulator_running=simulator_engine.is_running(match.id))


@router.get("/{match_id}/scorecard")
def get_scorecard(match_id: str, db: Session = Depends(get_db)) -> dict:
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")
    return build_full_scorecard(db, match, simulator_running=simulator_engine.is_running(match.id))


@router.get("/{match_id}/balls", response_model=BallsResponse)
def get_match_balls(
    match_id: str,
    since: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict:
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")
    balls = get_balls_since(db, match_id, since=since)
    return {"balls": [serialize_ball(b) for b in balls]}

