from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}

