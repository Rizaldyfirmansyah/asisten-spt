"""F-10 admin report."""
import csv
import io
import json
import math
import statistics
from collections import Counter
from datetime import date, datetime, time

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Pesan, UmpanBalik

CSV_FIELDS = ["id", "sesi_id", "peran", "isi_tersamar", "sumber_json", "skor_teratas", "status", "masked", "guide_id",
              "guide_step", "latensi_ms", "dibuat_pada"]


def _rows(db: Session, d_from: date | None, d_to: date | None) -> list[Pesan]:
    q = select(Pesan).order_by(Pesan.id)
    if d_from:
        q = q.where(Pesan.dibuat_pada >= datetime.combine(d_from, time.min))
    if d_to:
        q = q.where(Pesan.dibuat_pada <= datetime.combine(d_to, time.max))
    return list(db.scalars(q))


def build_report(db: Session, d_from: date | None, d_to: date | None) -> dict:
    rows = _rows(db, d_from, d_to)
    users = [r for r in rows if r.peran == "user"]
    ans = [r for r in rows if r.peran == "assistant"]
    lat = sorted(r.latensi_ms for r in ans if r.latensi_ms is not None)
    top = Counter(s["id"] for r in ans if r.sumber_json for s in json.loads(r.sumber_json))
    ids = {r.id for r in ans}
    fb = [f.nilai for f in db.scalars(select(UmpanBalik)) if f.pesan_id in ids]
    return {
        "periode": {"from": d_from.isoformat() if d_from else None, "to": d_to.isoformat() if d_to else None},
        "jumlah_pertanyaan": len(users),
        "per_status": dict(Counter(r.status for r in ans)),
        "latensi_ms": {"median": int(statistics.median(lat)), "p90": lat[math.ceil(0.9 * len(lat)) - 1],
                       "rata_rata": int(statistics.mean(lat))} if lat else {"median": 0, "p90": 0, "rata_rata": 0},
        "sumber_teratas": [{"id": i, "jumlah": n} for i, n in top.most_common(5)],
        "umpan_balik": {"positif": fb.count(1), "negatif": fb.count(-1)},
        "masked_count": sum(r.masked for r in users),
    }


def report_csv(db: Session, d_from: date | None, d_to: date | None) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, CSV_FIELDS)
    w.writeheader()
    for r in _rows(db, d_from, d_to):
        row = {f: getattr(r, f) for f in CSV_FIELDS}
        row["isi_tersamar"] = (row["isi_tersamar"] or "")[:2000]
        w.writerow(row)
    return buf.getvalue()
