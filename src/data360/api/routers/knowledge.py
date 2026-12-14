"""Foundation stub router for workstream c (knowledge)."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/status")
def status() -> dict:
    return {"status": "stub", "workstream": "knowledge", "ready": False}


@router.get("/")
def root() -> dict:
    return status()
