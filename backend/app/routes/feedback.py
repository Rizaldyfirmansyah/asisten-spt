from fastapi import APIRouter, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import Pesan, UmpanBalik
from app.schemas import FeedbackRequest

router = APIRouter()


@router.post("/feedback", status_code=201)
def feedback(body: FeedbackRequest, request: Request) -> dict:
    """F-07: upsert per message."""
    with Session(request.app.state.engine) as db:
        m = db.get(Pesan, body.message_id)
        if m is None or m.peran != "assistant":
            raise AppError(404, "NOT_FOUND", "Pesan tidak ditemukan.")
        fb = db.scalar(select(UmpanBalik).where(UmpanBalik.pesan_id == body.message_id))
        if fb is None:
            db.add(UmpanBalik(pesan_id=body.message_id, nilai=body.nilai, komentar=body.komentar))
        else:
            fb.nilai, fb.komentar = body.nilai, body.komentar
        db.commit()
    return {"ok": True}
