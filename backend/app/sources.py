import csv
from pathlib import Path

from sqlalchemy.orm import Session

from app.models import SumberDokumen

FIELDS = ("id", "judul", "url", "jenis", "penerbit", "tanggal_terbit", "tanggal_akses", "prioritas")


def read_catalog(csv_path: Path) -> list[dict]:
    with open(csv_path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sync_sumber_dokumen(engine, rows: list[dict]) -> None:
    with Session(engine) as db:
        for r in rows:
            db.merge(SumberDokumen(**{k: r[k] for k in FIELDS}))
        db.commit()
