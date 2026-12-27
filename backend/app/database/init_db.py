import logging
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models.models import InningsSummary, Match, User

logger = logging.getLogger(__name__)


def ensure_demo_match(db: Session) -> Match:
    match_id = settings.DEMO_MATCH_ID
    match = db.get(Match, match_id)
    if match is None:
        match = Match(
            id=match_id,
            match_name="Krikbuzz Premier Cup — Live Demo T20",
            team_a="India XI",
            team_b="Australia XI",
            total_overs=settings.SIMULATOR_OVERS_PER_INNINGS,
            status="live",
            current_innings=1,
            cycle_start_innings=1,
            batting_team="India XI",
            bowling_team="Australia XI",
            target=None,
            result_text=None,
            venue="Krikbuzz National Arena, Mumbai",
        )
        db.add(match)
        db.flush()

        summary = InningsSummary(
            match_id=match.id,
            innings=1,
            batting_team=match.batting_team,
            bowling_team=match.bowling_team,
            runs=0,
            wickets=0,
            legal_balls=0,
            extras=0,
            status="live",
        )
        db.add(summary)
        db.commit()
        db.refresh(match)
        logger.info("Created default live demo match '%s'.", match_id)
    return match


def ensure_admin_user(db: Session) -> User | None:
    if not settings.ADMIN_EMAIL or not settings.ADMIN_PASSWORD:
        logger.warning(
            "ADMIN_EMAIL or ADMIN_PASSWORD not set; skipping automatic admin seed. "
            "Configure them in .env or run seed.py."
        )
        return None

    email = settings.ADMIN_EMAIL.strip().lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        if existing.role != "admin":
            logger.warning("User %s exists with role=%s; not escalating automatically.", email, existing.role)
        return existing

    admin = User(
        name=settings.ADMIN_NAME.strip() or "Krikbuzz Admin",
        email=email,
        password_hash=hash_password(settings.ADMIN_PASSWORD),
        role="admin",
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    logger.info("Seeded initial admin account: %s", email)
    return admin


def init_database_state(db: Session) -> None:
    ensure_demo_match(db)
    ensure_admin_user(db)

