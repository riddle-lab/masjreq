"""Demo authentication routes."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from data360.config.settings import get_settings
from data360.identity.personas import DEMO_PERSONAS, get_persona

router = APIRouter(prefix="/auth")


class LoginRequest(BaseModel):
    persona: str
    password: str | None = None


class LoginResponse(BaseModel):
    token: str
    persona: str
    display_name: str
    side: str
    landing: str


@router.get("/demo-personas")
def demo_personas() -> dict:
    return {
        "personas": [
            {
                "id": p.id,
                "label": p.label,
                "display_name": p.display_name,
                "side": p.side,
                "landing": p.landing,
            }
            for p in DEMO_PERSONAS
        ]
    }


@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest) -> LoginResponse:
    settings = get_settings()
    persona = get_persona(body.persona)
    if persona is None:
        raise HTTPException(status_code=400, detail=f"Unknown persona: {body.persona}")
    if settings.auth_enforce and body.password != settings.demo_user_password:
        raise HTTPException(status_code=401, detail="Invalid password")
    # Demo JWT-shaped opaque token (not cryptographically verified in foundation stub).
    token = f"d360-demo.{persona.id}.{settings.auth_secret[:8]}"
    return LoginResponse(
        token=token,
        persona=persona.id,
        display_name=persona.display_name,
        side=persona.side,
        landing=persona.landing,
    )


@router.get("/me")
def me() -> dict:
    return {
        "sub": "demo",
        "persona": "treasury_manager",
        "display_name": "Layla Al-Hassan",
        "side": "business",
    }
