import json

import pytest
from app.models import Base, LangkahPanduan, SumberDokumen
from app.retriever import chroma_client
from scripts.seed import SeedError, seed
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from indexing.build_index import build, find_source
from tests.fakes import HashEmbedder


def test_build_index_report_and_skip_low(repo, settings):
    engine = create_engine(f"sqlite:///{settings.SQLITE_PATH}")
    Base.metadata.create_all(engine)
    rep = build(800, csv_path=repo / "data" / "sumber.csv", src_dir=repo / "data" / "sumber", chroma_dir=settings.CHROMA_DIR,
                embedder=HashEmbedder(), report_path=repo / "r.csv", engine=engine)
    assert {r["id"] for r in rep} == {"D01", "D02"}  # D03 is Rendah
    assert all(r["jumlah_chunk"] >= 1 for r in rep)
    col = chroma_client(settings.CHROMA_DIR).get_collection("spt_c800")
    meta = col.get(include=["metadatas"])["metadatas"][0]
    assert {"sumber_id", "judul", "url", "jenis", "tanggal_akses", "urutan_chunk"} <= set(meta)
    assert col.get()["ids"][0] == "D01-c800-0001"
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(SumberDokumen)) == 3
    assert (repo / "r.csv").read_text().startswith("id,berkas,halaman_total")


def test_missing_file_is_warning_not_error(repo, settings):
    (repo / "data" / "sumber" / "D02.md").unlink()
    rep = build(800, csv_path=repo / "data" / "sumber.csv", src_dir=repo / "data" / "sumber", chroma_dir=settings.CHROMA_DIR,
                embedder=HashEmbedder(), report_path=repo / "r.csv")
    assert [r for r in rep if r["id"] == "D02"][0]["berkas"] == ""


def test_md_has_priority_over_pdf(repo):
    (repo / "data" / "sumber" / "D01.pdf").write_bytes(b"%PDF")
    assert find_source(repo / "data" / "sumber", "D01").suffix == ".md"


def _guide(repo, steps, ringkasan=("ok",)):
    p = repo / "panduan.json"
    p.write_text(json.dumps({"panduan": [{"id": 1, "judul": "G", "deskripsi": "d", "langkah": steps,
                                          "ringkasan": list(ringkasan)}]}), encoding="utf-8")
    return p


def _eng(settings):
    return create_engine(f"sqlite:///{settings.SQLITE_PATH}")


def test_seed_ok_and_validation(repo, settings):
    e = _eng(settings)
    ok = [{"urutan": 1, "judul": "a", "isi": "b", "sumber_id": "D01"}, {"urutan": 2, "judul": "c", "isi": "d", "sumber_id": "D02"}]
    seed(repo / "data" / "sumber.csv", _guide(repo, ok), e)
    with Session(e) as db:
        assert db.scalar(select(func.count()).select_from(LangkahPanduan)) == 2
    bad_src = [{"urutan": 1, "judul": "a", "isi": "b", "sumber_id": "D99"}]
    with pytest.raises(SeedError, match="D99"):
        seed(repo / "data" / "sumber.csv", _guide(repo, bad_src), e)
    gap = [{"urutan": 1, "judul": "a", "isi": "b", "sumber_id": "D01"}, {"urutan": 3, "judul": "a", "isi": "b", "sumber_id": "D01"}]
    with pytest.raises(SeedError, match="1..N"):
        seed(repo / "data" / "sumber.csv", _guide(repo, gap), e)


def test_seed_rejects_todo_unless_allowed(repo, settings):
    e = _eng(settings)
    todo = [{"urutan": 1, "judul": "TODO", "isi": "x", "sumber_id": "D01"}]
    with pytest.raises(SeedError, match="TODO"):
        seed(repo / "data" / "sumber.csv", _guide(repo, todo), e)
    seed(repo / "data" / "sumber.csv", _guide(repo, todo), e, allow_todo=True)
