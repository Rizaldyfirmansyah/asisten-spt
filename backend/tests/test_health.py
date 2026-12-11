from app.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy import inspect

from tests.fakes import HashEmbedder


def test_schema_created_and_health_without_index(settings):
    app = create_app(settings, embedder=HashEmbedder())
    with TestClient(app) as c:
        assert c.get("/api/health").json() == {"status": "ok", "collection": "spt_c800", "chunks": 0, "documents": 0, "version": "1.0.0"}
    assert set(inspect(app.state.engine).get_table_names()) == {
        "sumber_dokumen", "panduan", "langkah_panduan", "sesi", "pesan", "umpan_balik"}
