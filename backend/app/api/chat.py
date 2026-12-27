from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.models import Match, User
from app.schemas.schemas import ChatCreateRequest
from app.services.chat_service import get_approved_chats, process_and_save_chat
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/api/matches", tags=["Chat"])


@router.get("/{match_id}/chat")
def list_chat_messages(
    match_id: str,
    limit: int = Query(default=80, ge=1, le=200),
    db: Session = Depends(get_db),
) -> dict:
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")
    return {"messages": get_approved_chats(db, match_id, limit=limit)}


@router.post("/{match_id}/chat", status_code=status.HTTP_201_CREATED)
async def send_chat_message(
    match_id: str,
    payload: ChatCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found")

    chat_data = await process_and_save_chat(db, current_user, match_id, payload.text)

    await ws_manager.broadcast(
        match_id,
        {
            "type": "chat",
            "match_id": match_id,
            **chat_data,
        },
    )
    return {"message": chat_data}

