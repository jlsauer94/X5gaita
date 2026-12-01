"""Local foundation API. No private-data routes before auth is implemented."""

import json
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError
from starlette.responses import Response

from . import __version__
from .auth_routes import create_auth_router
from .config import Settings
from .database import make_engine
from .jwt_auth import SupabaseVerifier
from .repository import read_dataset
from .schemas import Dataset


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps(
            {
                "level": record.levelname,
                "event": record.getMessage(),
                "logger": record.name,
            },
            ensure_ascii=False,
        )


def create_app(
    settings: Settings | None = None,
    engine: Engine | None = None,
    verifier: SupabaseVerifier | None = None,
) -> FastAPI:
    config = settings or Settings()
    owned_engine = engine is None
    db = engine or make_engine(config.database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        if owned_engine:
            db.dispose()

    app = FastAPI(
        title="NQS+ Dota Stats",
        version=__version__,
        lifespan=lifespan,
        docs_url="/docs" if config.app_env != "production" else None,
        redoc_url=None,
        openapi_url="/openapi.json" if config.app_env != "production" else None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Accept", "Content-Type", "Authorization"],
    )

    @app.exception_handler(SQLAlchemyError)
    async def database_error(_: Request, exc: SQLAlchemyError) -> JSONResponse:
        # Never emit connection URLs, SQL parameters or the exception string.
        logging.getLogger(__name__).error(
            "database_unavailable", extra={"error_type": type(exc).__name__}
        )
        return JSONResponse(
            status_code=503,
            content={
                "detail": "Banco indisponível. Verifique a conexão e execute as migrations locais.",
            },
        )

    @app.middleware("http")
    async def no_cache_private_responses(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.get("/api/v1/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/v1/version")
    def version() -> dict[str, str | bool]:
        return {
            "version": __version__,
            "demo_available": config.demo_enabled,
            "auth_available": config.auth_enabled,
            "phase": "17",
        }

    app.include_router(
        create_auth_router(
            config,
            db,
            (verifier or SupabaseVerifier(config)) if config.auth_enabled else None,
        )
    )

    if config.demo_enabled:

        @app.get("/api/v1/demo/dataset", response_model=Dataset)
        def dataset() -> Dataset:
            result = read_dataset(db)
            if result is None:
                raise HTTPException(404, "Demonstração não preparada. Execute o seed local.")
            return result

    return app


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logging.getLogger("nqs_plus_dota_stats").addHandler(handler)
logging.getLogger("nqs_plus_dota_stats").setLevel(logging.INFO)
app = create_app()
