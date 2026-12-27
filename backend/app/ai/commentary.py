import asyncio
import json
import logging

from app.ai.groq_client import GroqUnavailableError, chat_completion
from app.core.config import settings
from app.database.session import SessionLocal
from app.models.models import Ball
from app.services.cricket import ball_over_notation
from app.websocket.manager import ws_manager

logger = logging.getLogger(__name__)


async def generate_ball_commentary(ball_id: int) -> None:
    """Asynchronously generate one short commentary line for a recorded ball.

    Never raises to callers and never blocks ball creation or WebSocket delivery.
    """
    def _load_ball() -> dict | None:
        db = SessionLocal()
        try:
            b = db.get(Ball, ball_id)
            if b is None:
                return None
            return {
                "id": b.id,
                "match_id": b.match_id,
                "seq": b.seq,
                "innings": b.innings,
                "over_notation": ball_over_notation(b.over_number, b.ball_number),
                "batsman": b.batsman,
                "bowler": b.bowler,
                "runs": b.runs,
                "extras": b.extras,
                "extra_type": b.extra_type,
                "is_wicket": b.is_wicket,
                "dismissal_type": b.dismissal_type,
                "dismissed_batsman": b.dismissed_batsman,
                "total_runs": b.total_runs,
            }
        finally:
            db.close()

    ball_data = await asyncio.to_thread(_load_ball)
    if not ball_data:
        return

    commentary_text: str | None = None
    commentary_status = "unavailable"

    if settings.groq_configured:
        system_prompt = (
            "You are a concise, energetic cricket commentator. "
            "Write EXACTLY ONE short sentence (under 22 words) describing ONLY the ball JSON provided. "
            "Do not invent shot details not implied by the runs, do not invent match situations, scores, "
            "series names, or players not present in the JSON."
        )
        user_prompt = f"Ball data:\n{json.dumps(ball_data, ensure_ascii=False)}"
        try:
            raw = await chat_completion(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                feature="commentary",
                match_id=ball_data["match_id"],
                temperature=0.5,
                max_tokens=60,
            )
            cleaned = raw.strip().strip('"').replace("\n", " ")
            if cleaned:
                commentary_text = cleaned[:280]
                commentary_status = "generated"
        except GroqUnavailableError:
            commentary_status = "failed"
        except Exception as exc:
            logger.debug("Commentary generation error for ball_id=%s: %s", ball_id, exc)
            commentary_status = "failed"

    def _save() -> None:
        db = SessionLocal()
        try:
            b = db.get(Ball, ball_id)
            if b is None:
                return
            b.commentary = commentary_text
            b.commentary_status = commentary_status
            db.commit()
        finally:
            db.close()

    await asyncio.to_thread(_save)

    if commentary_text:
        await ws_manager.broadcast(
            ball_data["match_id"],
            {
                "type": "commentary",
                "seq": ball_data["seq"],
                "ball_id": ball_data["id"],
                "commentary": commentary_text,
                "commentary_status": commentary_status,
            },
        )

