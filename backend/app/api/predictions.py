from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.models import Match, Prediction, User
from app.schemas.schemas import LeaderboardResponse, PredictionCreateRequest
from app.services.prediction_service import (
    create_prediction,
    get_leaderboard,
    serialize_prediction,
)

router = APIRouter(prefix="/api/matches", tags=["Predictions"])


@router.post("/{match_id}/predictions", status_code=status.HTTP_201_CREATED)
def submit_prediction(
    match_id: str,
    payload: PredictionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")

    pred = create_prediction(
        db=db,
        user=current_user,
        match=match,
        innings=payload.innings,
        over=payload.over,
        bucket=payload.bucket,
    )
    return {"prediction": serialize_prediction(pred, user_name=current_user.name)}


@router.get("/{match_id}/predictions/me")
def get_my_predictions(
    match_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")

    preds = (
        db.query(Prediction)
        .filter(Prediction.match_id == match_id, Prediction.user_id == current_user.id)
        .order_by(Prediction.innings.desc(), Prediction.over_number.desc())
        .all()
    )
    return {"predictions": [serialize_prediction(p, user_name=current_user.name) for p in preds]}


@router.get("/{match_id}/leaderboard", response_model=LeaderboardResponse)
def read_leaderboard(match_id: str, db: Session = Depends(get_db)) -> dict:
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")
    return {"match_id": match_id, "leaderboard": get_leaderboard(db, match_id)}

