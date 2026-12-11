"""Validasi golden_set.csv dan kalibrasi.csv terhadap SRS §8.3 (struktur, bukan isi pajak).

Exit code 1 jika ada galat. Peringatan (kutipan tak ditemukan di teks dokumen) tidak menggagalkan.
Pemakaian: python eval/validate_sets.py [--allow-todo] [--skip-quotes]
"""
import argparse
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.common import ROOT, bootstrap, in_scope, norm, read_csv

bootstrap()


def jaccard(a: str, b: str) -> float:
    x, y = set(norm(a).split()), set(norm(b).split())
    return len(x & y) / len(x | y) if x | y else 0.0


def check_golden(rows: list[dict], catalog: set[str]) -> list[str]:
    errs = []
    if len(rows) != 60:
        errs.append(f"golden_set: harus 60 baris, ada {len(rows)}")
    if [r["id"] for r in rows] != [f"Q{i:02d}" for i in range(1, len(rows) + 1)]:
        errs.append("golden_set: id harus Q01..Q60 berurutan")
    for r in rows:
        q, cat = r["id"], r["kategori"]
        if cat not in {f"K{i}" for i in range(1, 8)}:
            errs.append(f"{q}: kategori '{cat}' bukan K1..K7")
        if cat == "K7":
            if r["dalam_cakupan"].strip() != "0" or any(r[k].strip() for k in ("jawaban_acuan", "sumber_id", "kutipan_bukti")):
                errs.append(f"{q}: K7 harus dalam_cakupan=0 dan jawaban/sumber/kutipan kosong")
            continue
        if not in_scope(r):
            errs.append(f"{q}: K1-K6 harus dalam_cakupan=1")
        if r["sumber_id"] not in catalog:
            errs.append(f"{q}: sumber_id '{r['sumber_id']}' tidak ada di sumber.csv")
        if not r["jawaban_acuan"].strip() or not r["kutipan_bukti"].strip():
            errs.append(f"{q}: jawaban_acuan dan kutipan_bukti wajib diisi")
        if len(r["kutipan_bukti"]) > 200:
            errs.append(f"{q}: kutipan_bukti {len(r['kutipan_bukti'])} karakter (maks 200)")
    if sum(in_scope(r) for r in rows) != 55 and len(rows) == 60:
        errs.append(f"golden_set: harus 55 baris dalam cakupan, ada {sum(in_scope(r) for r in rows)}")
    return errs


def check_kalibrasi(rows: list[dict], golden: list[dict]) -> list[str]:
    errs = []
    if len(rows) != 30:
        errs.append(f"kalibrasi: harus 30 baris, ada {len(rows)}")
    if [r["id"] for r in rows] != [f"C{i:02d}" for i in range(1, len(rows) + 1)]:
        errs.append("kalibrasi: id harus C01..C30 berurutan")
    ones = sum(in_scope(r) for r in rows)
    if len(rows) == 30 and ones != 15:
        errs.append(f"kalibrasi: harus 15 dalam_cakupan=1, ada {ones}")
    for r in rows:
        for g in golden:
            if jaccard(r["pertanyaan"], g["pertanyaan"]) >= 0.6:
                errs.append(f"{r['id']} mirip {g['id']} (Jaccard >= 0,6): dilarang SRS §8.3")
    return errs


def quote_warnings(rows: list[dict]) -> list[str]:
    from indexing.build_index import find_source
    from indexing.extract import extract

    cache: dict[str, str] = {}
    out = []
    for r in rows:
        did = r["sumber_id"]
        if not r["kutipan_bukti"].strip():
            continue
        if did not in cache:
            p = find_source(ROOT / "data" / "sumber", did)
            cache[did] = norm(" ".join(extract(p).pages)) if p else ""
        if norm(r["kutipan_bukti"]) not in cache[did]:
            out.append(f"{r['id']}: kutipan tidak ditemukan persis di {did} (cek salinan/tanda hubung PDF)")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow-todo", action="store_true")
    ap.add_argument("--skip-quotes", action="store_true")
    a = ap.parse_args()
    from app.sources import read_catalog

    catalog = {r["id"] for r in read_catalog(ROOT / "data" / "sumber.csv")}
    golden = read_csv(ROOT / "eval" / "golden_set.csv")
    kal = read_csv(ROOT / "eval" / "kalibrasi.csv")
    if not a.allow_todo and any("TODO" in " ".join(r.values()) for r in golden + kal):
        sys.exit("Masih ada teks TODO (pakai --allow-todo untuk pengembangan).")
    errs = check_golden(golden, catalog) + check_kalibrasi(kal, golden)
    warns = [] if a.skip_quotes or errs else quote_warnings(golden)
    for m in errs:
        print("GALAT  ", m)
    for m in warns:
        print("PERINGATAN", m)
    print(f"{len(errs)} galat, {len(warns)} peringatan")
    sys.exit(1 if errs else 0)
