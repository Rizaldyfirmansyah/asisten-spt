from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from sqlalchemy import create_engine
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import messages
from app.config import Settings, get_settings
from app.errors import AppError
from app.llm import get_llm_client
from app.models import Base
from app.pipeline import Deps
from app.retriever import Retriever
from app.routes import admin, chat, feedback, guides, health

_CODES = {401: "UNAUTHORIZED", 404: "NOT_FOUND", 429: "RATE_LIMITED"}


def _err(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


def create_app(settings: Settings | None = None, *, embedder=None, llm=None) -> FastAPI:
    """embedder/llm injectable for tests; defaults load the real e5 model once at startup (SRS §5.3)."""
    s = settings or get_settings()
    Path(s.SQLITE_PATH).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{s.SQLITE_PATH}")
    limiter = Limiter(key_func=get_remote_address)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        Base.metadata.create_all(engine)  # initial schema; no Alembic until the schema needs to change
        emb = embedder
        if emb is None:
            from app.embeddings import get_embedder

            emb = get_embedder(s)
        app.state.deps = Deps(s, engine, emb, Retriever(emb, s.CHROMA_DIR, s.RETRIEVAL_MODE), llm or get_llm_client(s))
        yield

    app = FastAPI(title="Asisten SPT Coretax", lifespan=lifespan)
    app.state.settings, app.state.engine, app.state.limiter = s, engine, limiter
    app.add_middleware(CORSMiddleware, allow_origins=s.CORS_ORIGINS.split(","), allow_methods=["*"], allow_headers=["*"])

    @app.exception_handler(AppError)
    async def _app_error(_, e: AppError):
        return _err(e.status, e.code, e.message)

    @app.exception_handler(RequestValidationError)
    async def _validation(_, e: RequestValidationError):
        question_bad = any(err["loc"][-1] == "question" for err in e.errors())
        return _err(422, "VALIDATION_ERROR", messages.EMPTY_QUESTION if question_bad else "Permintaan tidak valid.")

    @app.exception_handler(StarletteHTTPException)
    async def _http(_, e: StarletteHTTPException):
        return _err(e.status_code, _CODES.get(e.status_code, "INTERNAL_ERROR"), "Tidak ditemukan." if e.status_code == 404 else str(e.detail))

    @app.exception_handler(RateLimitExceeded)
    async def _rate(_, e):
        return _err(429, "RATE_LIMITED", messages.RATE_LIMITED)

    @app.exception_handler(Exception)
    async def _unhandled(_, e):  # no internal detail, and never echo request content
        return _err(500, "INTERNAL_ERROR", "Terjadi kesalahan pada server.")

    for r in (health.router, guides.router, feedback.router, admin.build_router(limiter), chat.build_router(limiter, s.RATE_LIMIT_PER_MIN)):
        app.include_router(r, prefix="/api")
    return app


app = create_app()
