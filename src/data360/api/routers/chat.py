"""Context chat — foundation returns a deterministic placeholder answer."""

from fastapi import APIRouter

from data360.domain.chat import ChatAnswer, ChatRequest

router = APIRouter()


@router.get("/status")
def status() -> dict:
    return {"status": "stub", "workstream": "chat", "ready": False}


@router.post("/ask", response_model=ChatAnswer)
def ask(body: ChatRequest) -> ChatAnswer:
    return ChatAnswer(
        decision=None,
        summary=(
            "Context runtime is not wired yet. "
            f"Received: {body.question[:200] or '(empty question)'}"
        ),
        context_id=body.context_id,
        status="stub",
    )
