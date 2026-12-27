import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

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

# Built frontend, copied here by the Dockerfile. Absent in local development.
STATIC_DIR = Path(__file__).resolve().parents[1] / "static"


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

    if STATIC_DIR.is_dir():

        @application.get("/{path:path}", include_in_schema=False)
        def frontend(path: str) -> FileResponse:
            if path == "api" or path.startswith("api/"):
                raise HTTPException(status_code=404)
            file = (STATIC_DIR / path).resolve()
            if file.is_relative_to(STATIC_DIR) and file.is_file():
                return FileResponse(file)
            return FileResponse(STATIC_DIR / "index.html")

    return application


app = create_app()

