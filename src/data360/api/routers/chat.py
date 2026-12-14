"""Context chat runtime APIs (Workstream D)."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from data360.contexts.runtime.orchestrator import ask as run_ask
from data360.domain.chat import ChatAnswer, ChatRequest

router = APIRouter()


@router.get("/status")
def status() -> dict:
    return {"status": "ok", "workstream": "chat", "ready": True}


@router.post("/ask", response_model=ChatAnswer)
def ask(body: ChatRequest) -> ChatAnswer:
    return run_ask(body)


@router.post("/ask/stream")
def ask_stream(body: ChatRequest) -> StreamingResponse:
    """Optional SSE — emits a single final ChatAnswer event (demo-friendly)."""

    def gen():
        answer = run_ask(body)
        payload = answer.model_dump_json()
        yield f"event: answer\ndata: {payload}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")
