import json

from fastapi import APIRouter, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import LangkahPanduan, Panduan, SumberDokumen

router = APIRouter()


@router.get("/guides")
def list_guides(request: Request) -> list[dict]:
    with Session(request.app.state.engine) as db:
        counts = dict(db.execute(select(LangkahPanduan.panduan_id, func.count()).group_by(LangkahPanduan.panduan_id)).all())
        return [{"id": g.id, "judul": g.judul, "deskripsi": g.deskripsi, "jumlah_langkah": counts.get(g.id, 0)}
                for g in db.scalars(select(Panduan).order_by(Panduan.id))]


@router.get("/guides/{guide_id}")
def get_guide(guide_id: int, request: Request) -> dict:
    with Session(request.app.state.engine) as db:
        g = db.get(Panduan, guide_id)
        if g is None:
            raise AppError(404, "NOT_FOUND", "Panduan tidak ditemukan.")
        steps = db.execute(select(LangkahPanduan, SumberDokumen).join(SumberDokumen, SumberDokumen.id == LangkahPanduan.sumber_id)
                           .where(LangkahPanduan.panduan_id == guide_id).order_by(LangkahPanduan.urutan)).all()
        return {"id": g.id, "judul": g.judul, "deskripsi": g.deskripsi,
                "langkah": [{"urutan": l.urutan, "judul": l.judul, "isi": l.isi,
                             "sumber": {"id": s.id, "title": s.judul, "url": s.url, "accessed": s.tanggal_akses}}
                            for l, s in steps],
                "ringkasan": json.loads(g.ringkasan_json)}
