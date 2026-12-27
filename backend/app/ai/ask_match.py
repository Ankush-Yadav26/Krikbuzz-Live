import json

from app.ai.groq_client import GroqUnavailableError, chat_completion


async def answer_match_question(
    question: str,
    verified_facts: dict,
    match_id: str,
) -> tuple[str, bool, str]:
    """Answer a fan's question using ONLY verified PostgreSQL match facts via Groq.

    Returns: (answer_text, grounded, source)
    """
    system_prompt = (
        "You are Krikbuzz Live's 'Ask the Match' AI cricket analyst. "
        "STRICT GROUNDING RULES:\n"
        "1. Answer ONLY using the verified JSON match facts provided below.\n"
        "2. NEVER invent scores, overs, player names, wickets, run rates, or historical facts.\n"
        "3. If the question cannot be answered from the provided JSON (for example, weather, "
        "past tournaments, future matches, player biographies, or stats not recorded yet), "
        "politely refuse and say you can only answer questions supported by the live match data.\n"
        "4. Be concise, accurate, and cite exact numbers from the JSON."
    )
    user_prompt = (
        f"Verified match data from database:\n"
        f"{json.dumps(verified_facts, ensure_ascii=False)}\n\n"
        f"Fan question: {question}"
    )

    try:
        answer = await chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            feature="ask",
            match_id=match_id,
            temperature=0.1,
            max_tokens=240,
        )
        return answer.strip(), True, "groq"
    except GroqUnavailableError as exc:
        raise exc

