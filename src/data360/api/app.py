"""FastAPI application factory for Data360."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from data360 import __version__
from data360.api import auth as auth_module
from data360.api.routers import (
    agents,
    ai,
    bi,
    chat,
    connectors,
    contexts,
    health,
    knowledge,
    lakehouse,
)
from data360.config.settings import get_settings
from data360.logging import configure_logging


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title="Data360",
        description="Mashreq treasury RFP demo — Data360 + Context Layer",
        version=__version__,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router, prefix="/api/v1", tags=["health"])
    app.include_router(auth_module.router, prefix="/api/v1", tags=["auth"])
    app.include_router(lakehouse.router, prefix="/api/v1/lakehouse", tags=["lakehouse"])
    app.include_router(knowledge.router, prefix="/api/v1/knowledge", tags=["knowledge"])
    app.include_router(contexts.router, prefix="/api/v1/contexts", tags=["contexts"])
    app.include_router(chat.router, prefix="/api/v1/chat", tags=["chat"])
    app.include_router(bi.router, prefix="/api/v1/bi", tags=["bi"])
    app.include_router(connectors.router, prefix="/api/v1/connectors", tags=["connectors"])
    app.include_router(agents.router, prefix="/api/v1/agents", tags=["agents"])
    app.include_router(ai.router, prefix="/api/v1/ai", tags=["ai"])
    return app
