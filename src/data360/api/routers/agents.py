"""Foundation stub router for workstream f (agents)."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/status")
def status() -> dict:
    return {"status": "stub", "workstream": "agents", "ready": False}


@router.get("/")
def root() -> dict:
    return status()
