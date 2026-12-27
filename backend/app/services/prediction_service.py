from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.models import Ball, Match, Prediction, User
from app.services.cricket import score_prediction_bucket


def create_prediction(
    db: Session,
    user: User,
    match: Match,
    innings: int,
    over: int,
    bucket: str,
) -> Prediction:
    if over < 1 or over > match.total_overs:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Over must be between 1 and {match.total_overs}",
        )

    if innings < match.current_innings:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Prediction locked: that innings has already finished",
        )

    # Check if the over has already started (any ball recorded for this innings & over)
    started_ball = (
        db.query(Ball.id)
        .filter(
            Ball.match_id == match.id,
            Ball.innings == innings,
            Ball.over_number == over,
        )
        .first()
    )
    if started_ball is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Prediction locked: innings {innings}, over {over} has already started",
        )

    existing = (
        db.query(Prediction)
        .filter(
            Prediction.user_id == user.id,
            Prediction.match_id == match.id,
            Prediction.innings == innings,
            Prediction.over_number == over,
        )
        .first()
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"You have already submitted a prediction for innings {innings}, over {over}",
        )

    prediction = Prediction(
        user_id=user.id,
        match_id=match.id,
        innings=innings,
        over_number=over,
        bucket=bucket,
        points=None,
        is_scored=False,
    )
    db.add(prediction)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate prediction for this over is not allowed",
        )
    db.refresh(prediction)
    return prediction


def score_predictions_for_over(
    db: Session,
    match_id: str,
    innings: int,
    over_number: int,
) -> int:
    """Score all unscored predictions for a completed over. Returns count scored."""
    unscored = (
        db.query(Prediction)
        .filter(
            Prediction.match_id == match_id,
            Prediction.innings == innings,
            Prediction.over_number == over_number,
            Prediction.is_scored.is_(False),
        )
        .all()
    )
    if not unscored:
        return 0

    actual_runs = (
        db.query(func.coalesce(func.sum(Ball.total_runs), 0))
        .filter(
            Ball.match_id == match_id,
            Ball.innings == innings,
            Ball.over_number == over_number,
        )
        .scalar()
    )
    actual_runs_int = int(actual_runs or 0)

    for pred in unscored:
        pts, actual_bucket = score_prediction_bucket(pred.bucket, actual_runs_int)
        pred.points = pts
        pred.actual_runs = actual_runs_int
        pred.actual_bucket = actual_bucket
        pred.is_scored = True

    db.commit()
    return len(unscored)


def serialize_prediction(pred: Prediction, user_name: str | None = None) -> dict:
    return {
        "id": pred.id,
        "user_id": pred.user_id,
        "user_name": user_name if user_name is not None else (pred.user.name if pred.user else None),
        "match_id": pred.match_id,
        "innings": pred.innings,
        "over": pred.over_number,
        "over_number": pred.over_number,
        "bucket": pred.bucket,
        "points": pred.points,
        "actual_runs": pred.actual_runs,
        "actual_bucket": pred.actual_bucket,
        "is_scored": pred.is_scored,
        "created_at": pred.created_at,
    }


def get_leaderboard(db: Session, match_id: str) -> list[dict]:
    preds = (
        db.query(Prediction, User.name)
        .join(User, User.id == Prediction.user_id)
        .filter(Prediction.match_id == match_id)
        .all()
    )

    agg: dict[int, dict] = {}
    for pred, name in preds:
        row = agg.setdefault(
            pred.user_id,
            {
                "user_id": pred.user_id,
                "name": name,
                "points": 0,
                "total_predictions": 0,
                "scored_predictions": 0,
                "exact_hits": 0,
            },
        )
        row["total_predictions"] += 1
        if pred.is_scored:
            row["scored_predictions"] += 1
            pts = int(pred.points or 0)
            row["points"] += pts
            if pts == 10:
                row["exact_hits"] += 1

    sorted_rows = sorted(
        agg.values(),
        key=lambda r: (-r["points"], -r["exact_hits"], -r["scored_predictions"], r["name"].lower()),
    )
    leaderboard = []
    for idx, row in enumerate(sorted_rows, start=1):
        leaderboard.append({"rank": idx, **row})
    return leaderboard

