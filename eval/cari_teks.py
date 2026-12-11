"""Bantu penyusun data uji: cari kata di dokumen sumber, tampilkan ID dokumen + halaman + konteks.

Pemakaian: python eval/cari_teks.py "konsep SPT" [--doc D14] [--lebar 160]
Hanya membaca; tidak mengubah data. Kutipan untuk golden_set tetap harus disalin manusia dari hasil ini.
"""
import argparse
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.common import ROOT, bootstrap

bootstrap()
from app.sources import read_catalog

from indexing.build_index import find_source
from indexing.extract import extract


def search(term: str, only: str | None, width: int) -> int:
    hits = 0
    for row in read_catalog(ROOT / "data" / "sumber.csv"):
        did = row["id"]
        if only and did != only:
            continue
        path = find_source(ROOT / "data" / "sumber", did)
        if path is None:
            continue
        for n, page in enumerate(extract(path).pages, 1):
            flat = " ".join(page.split())
            low = flat.lower()
            i = low.find(term.lower())
            while i != -1:
                hits += 1
                print(f"[{did} hlm.{n}] ...{flat[max(0, i - width // 2): i + width // 2]}...")
                i = low.find(term.lower(), i + 1)
    return hits


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("term")
    ap.add_argument("--doc")
    ap.add_argument("--lebar", type=int, default=160)
    a = ap.parse_args()
    print(f"{search(a.term, a.doc, a.lebar)} hasil")
