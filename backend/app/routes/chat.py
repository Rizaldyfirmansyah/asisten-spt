from fastapi import APIRouter, Request

from app.pipeline import run_pipeline
from app.schemas import ChatRequest


def build_router(limiter, per_min: int) -> APIRouter:
    r = APIRouter()

    @r.post("/chat")
    @limiter.limit(f"{per_min}/minute")
    async def chat(request: Request, body: ChatRequest) -> dict:
        """F-01 POST /api/chat"""
        res = await run_pipeline(request.app.state.deps, body.question, body.session_id, body.guide_context)
        return res.response

    return r
