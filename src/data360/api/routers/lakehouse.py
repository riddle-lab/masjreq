"""Foundation stub router for workstream b (lakehouse)."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/status")
def status() -> dict:
    return {"status": "stub", "workstream": "lakehouse", "ready": False}


@router.get("/")
def root() -> dict:
    return status()
