"""F-09 indexing CLI. Run from repo root: python -m indexing.build_index --size 800"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]

from app.retriever import chroma_client
from app.sources import read_catalog, sync_sumber_dokumen

from indexing.chunker import chunk_text
from indexing.extract import extract

SIZES = (500, 800, 1200)
INDEXED = {"Wajib", "Tinggi", "Sedang"}
REPORT_FIELDS = ["id", "berkas", "halaman_total", "halaman_rusak", "jumlah_chunk", "karakter"]


def find_source(src_dir: Path, doc_id: str) -> Path | None:
    """Priority: corrected .md, then .html, then .pdf."""
    return next((p for ext in (".md", ".html", ".pdf") if (p := src_dir / f"{doc_id}{ext}").exists()), None)


def build(size: int, *, csv_path: Path, src_dir: Path, chroma_dir: str, embedder=None, rebuild=False,
          include_low=False, report_path: Path | None = None, engine=None) -> list[dict]:
    """embedder=None -> extraction report only (--report)."""
    rows = read_catalog(csv_path)
    if engine is not None:
        sync_sumber_dokumen(engine, rows)
    col = None
    if embedder is not None:
        client = chroma_client(chroma_dir)
        name = f"spt_c{size}"
        if rebuild:
            try:
                client.delete_collection(name)
            except Exception:
                pass
        col = client.get_or_create_collection(name, metadata={"hnsw:space": "cosine"})
    report = []
    for r in rows:
        if r["prioritas"] not in INDEXED and not (include_low and r["prioritas"] == "Rendah"):
            continue
        f = find_source(src_dir, r["id"])
        if f is None:
            print(f"PERINGATAN: berkas {r['id']} tidak ditemukan, dilewati", file=sys.stderr)
            report.append(dict(id=r["id"], berkas="", halaman_total=0, halaman_rusak=0, jumlah_chunk=0, karakter=0))
            continue
        ex = extract(f)
        text = ex.text
        chunks = chunk_text(text, size)
        if col is not None:
            col.delete(where={"sumber_id": r["id"]})  # drop stale chunks of an updated document
            for i in range(0, len(chunks), 32):
                batch = chunks[i:i + 32]
                col.upsert(
                    ids=[f"{r['id']}-c{size}-{i + j + 1:04d}" for j in range(len(batch))],
                    embeddings=embedder.embed_passages([f"{r['judul']}\n{c}" for c in batch]),
                    documents=batch,
                    metadatas=[dict(sumber_id=r["id"], judul=r["judul"], url=r["url"], jenis=r["jenis"],
                                    tanggal_akses=r["tanggal_akses"], urutan_chunk=i + j + 1) for j in range(len(batch))],
                )
        report.append(dict(id=r["id"], berkas=f.name, halaman_total=len(ex.pages), halaman_rusak=len(ex.broken_pages),
                           jumlah_chunk=len(chunks), karakter=len(text)))
    rp = report_path or ROOT / "storage" / "index_report.csv"
    rp.parent.mkdir(parents=True, exist_ok=True)
    with open(rp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, REPORT_FIELDS)
        w.writeheader()
        w.writerows(report)
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, choices=SIZES, default=800)
    ap.add_argument("--all-sizes", action="store_true")
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--report", action="store_true", help="extraction report only")
    ap.add_argument("--include-low", action="store_true")
    a = ap.parse_args()

    from app.config import get_settings
    from app.models import Base
    from sqlalchemy import create_engine

    s = get_settings()
    engine = create_engine(f"sqlite:///{s.SQLITE_PATH}")
    Base.metadata.create_all(engine)
    embedder = None
    if not a.report:
        from app.embeddings import E5Embedder

        embedder = E5Embedder(s.EMBED_MODEL)
    for size in SIZES if a.all_sizes else (a.size,):
        rep = build(size, csv_path=ROOT / "data" / "sumber.csv", src_dir=ROOT / "data" / "sumber", chroma_dir=s.CHROMA_DIR,
                    embedder=embedder, rebuild=a.rebuild, include_low=a.include_low, engine=engine)
        print(f"c{size}: {sum(r['jumlah_chunk'] for r in rep)} chunk dari {sum(1 for r in rep if r['berkas'])} dokumen")


if __name__ == "__main__":
    main()
