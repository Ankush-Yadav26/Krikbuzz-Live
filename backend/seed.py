"""Seed script to create initial admin user and default demo match safely.

Usage:
    python seed.py
"""
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.core.config import settings
from app.database.init_db import ensure_admin_user, ensure_demo_match
from app.database.session import SessionLocal

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def main() -> None:
    db = SessionLocal()
    try:
        match = ensure_demo_match(db)
        print(f"Demo match ready: {match.id} ({match.team_a} vs {match.team_b})")

        if not settings.ADMIN_PASSWORD:
            print(
                "ADMIN_PASSWORD is not set in environment/.env. "
                "Set ADMIN_EMAIL and ADMIN_PASSWORD to seed an admin account."
            )
            return

        admin = ensure_admin_user(db)
        if admin:
            print(f"Admin account ready: {admin.email} (role={admin.role})")
    finally:
        db.close()


if __name__ == "__main__":
    main()

