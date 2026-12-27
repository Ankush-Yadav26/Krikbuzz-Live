from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.ask_match import answer_match_question
from app.ai.groq_client import GroqUnavailableError
from app.database.session import get_db
from app.models.models import Match
from app.schemas.schemas import AskRequest, AskResponse
from app.services.cricket import build_verified_match_facts
from app.services.match_service import get_cycle_balls

router = APIRouter(prefix="/api/matches", tags=["Ask the Match"])


@router.post("/{match_id}/ask", response_model=AskResponse)
async def ask_the_match(
    match_id: str,
    payload: AskRequest,
    db: Session = Depends(get_db),
) -> AskResponse:
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")

    cycle_balls = get_cycle_balls(db, match)
    facts = build_verified_match_facts(match, cycle_balls)

    try:
        answer, grounded, source = await answer_match_question(
            question=payload.question,
            verified_facts=facts,
            match_id=match_id,
        )
        return AskResponse(answer=answer, grounded=grounded, source=source)
    except GroqUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Ask the Match AI service is unavailable: {exc}",
        )

