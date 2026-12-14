"""Foundation stub router for workstream f (ai)."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/status")
def status() -> dict:
    return {"status": "stub", "workstream": "ai", "ready": False}


@router.get("/")
def root() -> dict:
    return status()
