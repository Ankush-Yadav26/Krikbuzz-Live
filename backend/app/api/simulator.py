from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import require_admin
from app.database.session import get_db
from app.models.models import Match, User
from app.schemas.schemas import SimulatorRequest, SimulatorStatusResponse
from app.services.match_service import get_last_seq
from app.simulator.engine import simulator_engine

router = APIRouter(prefix="/api/matches", tags=["Simulator"])


@router.post("/{match_id}/simulate", response_model=SimulatorStatusResponse)
async def control_simulator(
    match_id: str,
    payload: SimulatorRequest | None = Body(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> SimulatorStatusResponse:
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")

    action = (payload.action if payload and payload.action else "start")

    if action == "start":
        started = await simulator_engine.start(match_id)
        message = (
            f"Simulator started for match '{match_id}'."
            if started
            else f"Simulator is already running for match '{match_id}' (no duplicate started)."
        )
    elif action == "stop":
        stopped = await simulator_engine.stop(match_id)
        message = (
            f"Simulator stopped for match '{match_id}'."
            if stopped
            else f"Simulator was not running for match '{match_id}'."
        )
    elif action == "step":
        ball = await simulator_engine.generate_next_ball(match_id)
        message = f"Generated delivery seq={ball['seq']}." if ball else "No ball generated."
    else:
        message = "Simulator status retrieved."

    last_seq = get_last_seq(db, match_id)
    return SimulatorStatusResponse(
        match_id=match_id,
        running=simulator_engine.is_running(match_id),
        interval_seconds=settings.SIMULATOR_INTERVAL_SECONDS,
        last_seq=last_seq,
        status=match.status,
        message=message,
        details=simulator_engine.status_snapshot(match_id),
    )

