import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, ask, auth, chat, health, matches, predictions, simulator, ws
from app.core.config import settings
from app.database.init_db import init_database_state
from app.database.session import Base, SessionLocal, engine
from app.simulator.engine import simulator_engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        # Ensure schema tables exist for smooth dev startup (Alembic remains primary migration tool)
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            init_database_state(db)
        finally:
            db.close()

        if settings.SIMULATOR_AUTO_START:
            await simulator_engine.start(settings.DEMO_MATCH_ID)
    except Exception as exc:
        logger.exception("Startup initialization warning: %s", exc)

    yield

    await simulator_engine.stop_all()


def create_app() -> FastAPI:
    application = FastAPI(
        title=settings.APP_NAME,
        description="Real-time cricket match centre with WebSockets, predictions, chat moderation, and Groq AI.",
        version="1.0.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(matches.router)
    application.include_router(predictions.router)
    application.include_router(chat.router)
    application.include_router(ask.router)
    application.include_router(simulator.router)
    application.include_router(admin.router)
    application.include_router(ws.router)

    return application


app = create_app()

