"""Health endpoint."""

from fastapi import APIRouter

from data360 import __version__
from data360.config.settings import get_settings

router = APIRouter()


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    return {"status": "ok", "version": __version__, "as_of": settings.demo_as_of}
