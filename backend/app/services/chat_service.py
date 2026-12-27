from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ai.moderation import moderate_chat_message
from app.core.config import settings
from app.core.rate_limiter import SlidingWindowRateLimiter
from app.models.models import Chat, User

chat_rate_limiter = SlidingWindowRateLimiter(
    max_requests=settings.CHAT_RATE_LIMIT_MAX,
    window_seconds=settings.CHAT_RATE_LIMIT_WINDOW_SECONDS,
)


def serialize_chat(chat: Chat, user_name: str | None = None, user_role: str | None = None) -> dict:
    return {
        "id": chat.id,
        "user_id": chat.user_id,
        "user_name": user_name if user_name is not None else (chat.user.name if chat.user else "Fan"),
        "user_role": user_role if user_role is not None else (chat.user.role if chat.user else "fan"),
        "match_id": chat.match_id,
        "text": chat.text,
        "moderation_status": chat.moderation_status,
        "moderation_reason": chat.moderation_reason,
        "created_at": chat.created_at.isoformat() if chat.created_at else None,
    }


def get_approved_chats(db: Session, match_id: str, limit: int = 80) -> list[dict]:
    rows = (
        db.query(Chat, User.name, User.role)
        .join(User, User.id == Chat.user_id)
        .filter(Chat.match_id == match_id, Chat.moderation_status == "approved")
        .order_by(Chat.created_at.desc(), Chat.id.desc())
        .limit(limit)
        .all()
    )
    rows.reverse()
    return [serialize_chat(chat, name, role) for chat, name, role in rows]


async def process_and_save_chat(
    db: Session,
    user: User,
    match_id: str,
    text: str,
) -> dict:
    allowed_rate, retry_after = await chat_rate_limiter.check_and_record(f"chat:{user.id}:{match_id}")
    if not allowed_rate:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded: max {settings.CHAT_RATE_LIMIT_MAX} messages per "
                   f"{int(settings.CHAT_RATE_LIMIT_WINDOW_SECONDS)} seconds. Try again in {retry_after}s.",
            headers={"Retry-After": str(retry_after)},
        )

    mod = await moderate_chat_message(text, match_id=match_id)

    chat = Chat(
        user_id=user.id,
        match_id=match_id,
        text=text,
        moderation_status=mod.status,
        moderation_reason=mod.reason,
    )
    db.add(chat)
    db.commit()
    db.refresh(chat)

    if mod.status == "blocked":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Message blocked by AI moderation: {mod.reason}",
        )

    if mod.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=mod.reason,
        )

    return serialize_chat(chat, user.name, user.role)

