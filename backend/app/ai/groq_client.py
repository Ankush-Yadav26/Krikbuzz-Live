import logging
import time
from typing import Any

import httpx

from app.core.config import settings
from app.database.session import SessionLocal
from app.models.models import AILog

logger = logging.getLogger(__name__)


class GroqUnavailableError(RuntimeError):
    """Raised when Groq API is not configured or unreachable."""


def record_ai_log(
    feature: str,
    status: str,
    latency_ms: int = 0,
    match_id: str | None = None,
    detail: str | None = None,
) -> None:
    db = SessionLocal()
    try:
        log = AILog(
            match_id=match_id,
            feature=feature,
            status=status,
            latency_ms=max(0, int(latency_ms)),
            detail=(detail[:250] if detail else None),
        )
        db.add(log)
        db.commit()
    except Exception as exc:
        logger.debug("Failed to write AILog: %s", exc)
        db.rollback()
    finally:
        db.close()


async def chat_completion(
    messages: list[dict[str, str]],
    *,
    feature: str,
    match_id: str | None = None,
    temperature: float = 0.4,
    max_tokens: int = 180,
    response_format: dict[str, Any] | None = None,
) -> str:
    """Call Groq OpenAI-compatible chat completions API from the backend only."""
    if not settings.groq_configured:
        record_ai_log(feature=feature, status="unconfigured", match_id=match_id, detail="GROQ_API_KEY not set")
        raise GroqUnavailableError("GROQ_API_KEY is not configured on the backend.")

    url = f"{settings.GROQ_BASE_URL.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload: dict[str, Any] = {
        "model": settings.GROQ_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if response_format:
        payload["response_format"] = response_format

    start = time.monotonic()
    try:
        async with httpx.AsyncClient(timeout=settings.GROQ_TIMEOUT_SECONDS) as client:
            resp = await client.post(url, headers=headers, json=payload)
        latency_ms = int((time.monotonic() - start) * 1000)

        if resp.status_code >= 400:
            detail = f"Groq HTTP {resp.status_code}: {resp.text[:160]}"
            logger.warning("Groq API error (%s): %s", feature, detail)
            record_ai_log(feature=feature, status="error", latency_ms=latency_ms, match_id=match_id, detail=detail)
            raise GroqUnavailableError(detail)

        data = resp.json()
        content = data["choices"][0]["message"]["content"].strip()
        record_ai_log(feature=feature, status="success", latency_ms=latency_ms, match_id=match_id, detail=settings.GROQ_MODEL)
        return content
    except GroqUnavailableError:
        raise
    except Exception as exc:
        latency_ms = int((time.monotonic() - start) * 1000)
        detail = f"{type(exc).__name__}: {exc}"
        logger.warning("Groq request failed (%s): %s", feature, detail)
        record_ai_log(feature=feature, status="error", latency_ms=latency_ms, match_id=match_id, detail=detail)
        raise GroqUnavailableError(detail) from exc

