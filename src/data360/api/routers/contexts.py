"""Foundation stub router for workstream d (contexts)."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/status")
def status() -> dict:
    return {"status": "stub", "workstream": "contexts", "ready": False}


@router.get("/")
def root() -> dict:
    return status()
