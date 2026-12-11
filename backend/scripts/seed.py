"""Seed SQLite from data/sumber.csv + data/panduan.json. Run: python scripts/seed.py [--allow-todo]"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.models import Base, LangkahPanduan, Panduan
from app.sources import read_catalog, sync_sumber_dokumen
from sqlalchemy import create_engine, delete
from sqlalchemy.orm import Session


class SeedError(Exception):
    pass


def seed(csv_path: Path, json_path: Path, engine, allow_todo: bool = False) -> None:
    rows = read_catalog(csv_path)
    ids = {r["id"] for r in rows}
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))["panduan"]
    for g in data:  # validate everything before writing anything
        if [s["urutan"] for s in g["langkah"]] != list(range(1, len(g["langkah"]) + 1)):
            raise SeedError(f"panduan {g['id']}: urutan langkah harus 1..N berurutan")
        for s in g["langkah"]:
            if s["sumber_id"] not in ids:
                raise SeedError(f"panduan {g['id']} langkah {s['urutan']}: sumber_id {s['sumber_id']} tidak ada di sumber.csv")
        if not allow_todo and "TODO" in json.dumps(g, ensure_ascii=False):
            raise SeedError(f"panduan {g['id']}: masih ada teks TODO (pakai --allow-todo hanya untuk pengembangan)")
    Base.metadata.create_all(engine)
    sync_sumber_dokumen(engine, rows)
    with Session(engine) as db:
        db.execute(delete(LangkahPanduan))
        db.execute(delete(Panduan))
        for g in data:
            db.add(Panduan(id=g["id"], judul=g["judul"], deskripsi=g["deskripsi"],
                           ringkasan_json=json.dumps(g.get("ringkasan", []), ensure_ascii=False)))
            db.add_all(LangkahPanduan(panduan_id=g["id"], urutan=s["urutan"], judul=s["judul"], isi=s["isi"],
                                      sumber_id=s["sumber_id"]) for s in g["langkah"])
        db.commit()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow-todo", action="store_true")
    a = ap.parse_args()
    from app.config import get_settings

    engine = create_engine(f"sqlite:///{get_settings().SQLITE_PATH}")
    try:
        seed(ROOT / "data" / "sumber.csv", ROOT / "data" / "panduan.json", engine, a.allow_todo)
    except SeedError as e:
        sys.exit(f"GAGAL: {e}")
    print("seed selesai")


if __name__ == "__main__":
    main()
