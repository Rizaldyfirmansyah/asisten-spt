
import pytest
from app.config import Settings
from app.llm import FakeLLMClient
from app.main import create_app
from fastapi.testclient import TestClient

from tests.fakes import HashEmbedder

CATALOG = (
    "id,judul,url,jenis,penerbit,tanggal_terbit,tanggal_akses,prioritas,kategori,catatan\n"
    "D01,Panduan Konsep SPT,https://example.test/d01,panduan,DJP,2026-01-01,2026-11-21,Wajib,K1,\n"
    "D02,Kode Otorisasi DJP,https://example.test/d02,artikel,DJP,2026-01-01,2026-11-21,Tinggi,K1,\n"
    "D03,Latar Belakang,https://example.test/d03,siaran_pers,DJP,2026-01-01,2026-11-21,Rendah,-,\n"
)
DOC1 = ("Cara membuat konsep SPT di Coretax.\n\n1. Masuk ke Coretax lalu pilih menu Surat Pemberitahuan.\n"
        "2. Pilih Konsep SPT dan tekan tombol Buat Konsep SPT.\n\n3. Isi bagian induk lalu simpan konsep.")
DOC2 = ("Kode Otorisasi DJP adalah sarana tanda tangan elektronik.\n\nBuat kode otorisasi dengan passphrase "
        "pada menu Profil di Coretax.")


@pytest.fixture
def repo(tmp_path):
    """Temp repo layout: data/sumber.csv + data/sumber/*.md"""
    (tmp_path / "data" / "sumber").mkdir(parents=True)
    (tmp_path / "data" / "sumber.csv").write_text(CATALOG, encoding="utf-8")
    (tmp_path / "data" / "sumber" / "D01.md").write_text(DOC1, encoding="utf-8")
    (tmp_path / "data" / "sumber" / "D02.md").write_text(DOC2, encoding="utf-8")
    return tmp_path


@pytest.fixture
def settings(tmp_path):
    return Settings(SQLITE_PATH=str(tmp_path / "t.db"), CHROMA_DIR=str(tmp_path / "chroma"), SCORE_THRESHOLD=0.2,
                    ADMIN_TOKEN="rahasia-uji", _env_file=None)


@pytest.fixture
def indexed(settings, repo):
    """Chroma collection spt_c800 built from the temp repo with the hash embedder."""
    from indexing.build_index import build

    build(800, csv_path=repo / "data" / "sumber.csv", src_dir=repo / "data" / "sumber", chroma_dir=settings.CHROMA_DIR,
          embedder=HashEmbedder(), report_path=repo / "report.csv")
    return settings


@pytest.fixture
def llm():
    return FakeLLMClient()


@pytest.fixture
def client(indexed, llm):
    with TestClient(create_app(indexed, embedder=HashEmbedder(), llm=llm)) as c:
        c.llm = llm
        yield c
