from fastapi import APIRouter, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import SumberDokumen

router = APIRouter()


@router.get("/health")
def health(request: Request) -> dict:
    """GET /api/health (SRS §4.1)."""
    s = request.app.state.settings
    with Session(request.app.state.engine) as db:
        docs = db.scalar(select(func.count()).select_from(SumberDokumen)) or 0
    return {"status": "ok", "collection": s.CHROMA_COLLECTION,
            "chunks": request.app.state.deps.retriever.count(s.CHROMA_COLLECTION), "documents": docs, "version": "1.0.0"}
