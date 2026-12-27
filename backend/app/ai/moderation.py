import json
import logging
from dataclasses import dataclass

from app.ai.groq_client import GroqUnavailableError, chat_completion

logger = logging.getLogger(__name__)


@dataclass
class ModerationResult:
    allowed: bool
    status: str  # "approved" | "blocked" | "error"
    reason: str


async def moderate_chat_message(text: str, match_id: str | None = None) -> ModerationResult:
    """Use Groq LLM to moderate a fan chat message BEFORE publishing.

    Safety policy:
    - Never silently publish content when moderation fails or is unconfigured.
    - Returns status='error' so the API layer rejects with HTTP 503 rather than
      bypassing moderation.
    """
    system_prompt = (
        "You are a strict live sports chat moderator for a family-friendly cricket app. "
        "Classify whether the user's message is safe to publish. "
        "BLOCK any message containing abuse, insults, harassment, hate speech, slurs, "
        "threats of violence, sexually explicit content, severe profanity, doxxing, or spam scams. "
        "ALLOW normal cricket excitement, friendly banter, cheering, and match commentary. "
        "Respond strictly with JSON: {\"allowed\": true/false, \"reason\": \"short reason\"}."
    )
    user_prompt = f"Message to moderate:\n{text}"

    try:
        raw = await chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            feature="moderation",
            match_id=match_id,
            temperature=0.0,
            max_tokens=80,
            response_format={"type": "json_object"},
        )
    except GroqUnavailableError as exc:
        logger.warning("Moderation unavailable (failing closed): %s", exc)
        return ModerationResult(
            allowed=False,
            status="error",
            reason="Chat moderation service is temporarily unavailable. Message was not published.",
        )

    try:
        parsed = json.loads(raw)
        allowed = bool(parsed.get("allowed", False))
        reason = str(parsed.get("reason") or ("Safe message" if allowed else "Inappropriate content")).strip()[:200]
        return ModerationResult(
            allowed=allowed,
            status="approved" if allowed else "blocked",
            reason=reason,
        )
    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        logger.warning("Failed to parse Groq moderation response (%s): %r", exc, raw)
        return ModerationResult(
            allowed=False,
            status="error",
            reason="Unable to verify message safety. Message was not published.",
        )

