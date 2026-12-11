import json

import httpx
import pytest
from app.llm import GroqClient, LLMUnavailable
from app.main import create_app
from fastapi.testclient import TestClient
from scripts.seed import seed

from tests.fakes import HashEmbedder

Q = "Bagaimana cara membuat konsep SPT di Coretax?"


@pytest.fixture
def seeded(client, repo, settings):
    steps = [{"urutan": i, "judul": f"Langkah {i}", "isi": f"isi {i}", "sumber_id": "D01"} for i in (1, 2, 3)]
    (repo / "g.json").write_text(json.dumps({"panduan": [{"id": 1, "judul": "SPT Tahunan OP Karyawan", "deskripsi": "d",
                                                         "langkah": steps, "ringkasan": ["cek A"]}]}))
    seed(repo / "data" / "sumber.csv", repo / "g.json", client.app.state.engine)
    return client


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok", "collection": "spt_c800", "chunks": 2,
                                                 "documents": 0, "version": "1.0.0"}


def test_guides(seeded):  # AC-04.1 / BB-05
    assert seeded.get("/api/guides").json() == [{"id": 1, "judul": "SPT Tahunan OP Karyawan", "deskripsi": "d", "jumlah_langkah": 3}]
    g = seeded.get("/api/guides/1").json()
    assert [s["urutan"] for s in g["langkah"]] == [1, 2, 3]
    assert g["langkah"][0]["sumber"]["id"] == "D01" and g["ringkasan"] == ["cek A"]
    r = seeded.get("/api/guides/99")
    assert r.status_code == 404 and r.json()["error"]["code"] == "NOT_FOUND"


def test_contextual_question_has_active_step(seeded):  # F-05 / BB-07
    b = seeded.post("/api/chat", json={"question": "apa maksudnya?", "guide_context": {"guide_id": 1, "step": 2}}).json()
    assert b["status"] in {"answered", "warning", "not_found"}
    last = seeded.llm.calls[-1]["messages"][-1]["content"] if seeded.llm.calls else ""
    if seeded.llm.calls:
        assert "LANGKAH AKTIF:\nLangkah 2: Langkah 2\nisi 2" in last
    assert seeded.post("/api/chat", json={"question": "x", "guide_context": {"guide_id": 1, "step": 9}}).status_code == 404


def test_feedback_upsert(client):  # AC-07.1 / BB-09
    mid = client.post("/api/chat", json={"question": Q}).json()["message_id"]
    assert client.post("/api/feedback", json={"message_id": mid, "nilai": 1, "komentar": "membantu"}).status_code == 201
    assert client.post("/api/feedback", json={"message_id": mid, "nilai": -1}).json() == {"ok": True}
    rep = client.get("/api/admin/report", headers={"X-Admin-Token": "rahasia-uji"}).json()
    assert rep["umpan_balik"] == {"positif": 0, "negatif": 1}
    assert client.post("/api/feedback", json={"message_id": mid, "nilai": 5}).status_code == 422
    assert client.post("/api/feedback", json={"message_id": 9999, "nilai": 1}).status_code == 404
    assert client.post("/api/feedback", json={"message_id": mid - 1, "nilai": 1}).status_code == 404  # user message


def test_admin_auth_and_report(client):  # AC-10.1
    assert client.get("/api/admin/report").status_code == 401
    assert client.get("/api/admin/report", headers={"X-Admin-Token": "salah"}).status_code == 401
    client.post("/api/chat", json={"question": "NIK 3201234567890001 konsep SPT Coretax"})
    client.post("/api/chat", json={"question": Q})
    h = {"X-Admin-Token": "rahasia-uji"}
    rep = client.get("/api/admin/report", headers=h).json()
    assert rep["jumlah_pertanyaan"] == 2 and rep["masked_count"] == 1 and rep["per_status"]["answered"] == 2
    assert rep["sumber_teratas"][0]["id"] == "D01" and rep["latensi_ms"]["p90"] >= rep["latensi_ms"]["median"]
    csv_ = client.get("/api/admin/report?format=csv", headers=h)
    assert csv_.headers["content-type"].startswith("text/csv") and csv_.text.startswith("id,sesi_id,peran")
    assert "3201234567890001" not in csv_.text
    assert client.get("/api/admin/report?from=2099-01-01", headers=h).json()["jumlah_pertanyaan"] == 0


def test_admin_closed_when_token_unset(indexed, llm):
    indexed.ADMIN_TOKEN = ""
    with TestClient(create_app(indexed, embedder=HashEmbedder(), llm=llm)) as c:
        assert c.get("/api/admin/report", headers={"X-Admin-Token": ""}).status_code == 401


def test_rate_limit_429(indexed, llm):  # NF-07
    indexed.RATE_LIMIT_PER_MIN = 2
    with TestClient(create_app(indexed, embedder=HashEmbedder(), llm=llm)) as c:
        codes = [c.post("/api/chat", json={"question": Q}).status_code for _ in range(3)]
        assert codes == [200, 200, 429]
        r = c.post("/api/chat", json={"question": Q})
        assert r.json() == {"error": {"code": "RATE_LIMITED", "message": "Terlalu banyak pertanyaan dalam waktu singkat. Tunggu sebentar lalu coba lagi."}}


def test_unknown_route_uses_error_format(client):
    r = client.get("/api/tidak-ada")
    assert r.status_code == 404 and r.json()["error"]["code"] == "NOT_FOUND"


def _groq(handler, **kw):
    return GroqClient("k", "model-x", transport=httpx.MockTransport(handler), backoff_s=0, **kw)


async def test_groq_ok_and_payload():
    seen = {}

    def handler(req):
        seen["body"], seen["auth"] = json.loads(req.content), req.headers["authorization"]
        return httpx.Response(200, json={"choices": [{"message": {"content": "halo"}}]})

    out = await _groq(handler).generate("SYS", [{"role": "user", "content": "u"}], temperature=0.1, max_tokens=800, timeout_s=5)
    assert out == "halo" and seen["auth"] == "Bearer k"
    assert seen["body"]["messages"][0] == {"role": "system", "content": "SYS"} and seen["body"]["temperature"] == 0.1


async def test_groq_retries_5xx_once_then_fails():
    n = {"c": 0}

    def handler(req):
        n["c"] += 1
        return httpx.Response(503)

    with pytest.raises(LLMUnavailable):
        await _groq(handler).generate("s", [], temperature=0.1, max_tokens=1, timeout_s=1)
    assert n["c"] == 2


async def test_groq_timeout_then_success():
    n = {"c": 0}

    def handler(req):
        n["c"] += 1
        if n["c"] == 1:
            raise httpx.ReadTimeout("t")
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    assert await _groq(handler).generate("s", [], temperature=0.1, max_tokens=1, timeout_s=1) == "ok"


async def test_groq_429_no_retry_and_missing_key():
    n = {"c": 0}

    def handler(req):
        n["c"] += 1
        return httpx.Response(429)

    with pytest.raises(LLMUnavailable):
        await _groq(handler).generate("s", [], temperature=0.1, max_tokens=1, timeout_s=1)
    assert n["c"] == 1
    with pytest.raises(LLMUnavailable):
        await GroqClient("", "m").generate("s", [], temperature=0.1, max_tokens=1, timeout_s=1)


def test_admin_login_session_and_report(client):  # F-11
    assert client.post("/api/admin/login", json={"password": "salah"}).status_code == 401
    r = client.post("/api/admin/login", json={"password": "rahasia-uji"})
    assert r.status_code == 200 and r.json()["expires_in"] == 8 * 3600
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    assert client.get("/api/admin/report", headers=h).status_code == 200
    assert client.get("/api/admin/report?format=csv", headers=h).headers["content-type"].startswith("text/csv")
    assert client.get("/api/admin/report", headers={"Authorization": "Bearer ngawur"}).status_code == 401
    assert client.get("/api/admin/report", headers={"Authorization": "Bearer " + r.json()["token"][:-4] + "AAAA"}).status_code == 401


def test_admin_session_expiry_and_secret_rotation():
    from app.routes.admin import SESSION_SECONDS, make_session, valid_session

    tok = make_session("s1", now=1_000_000)
    assert valid_session("s1", tok, now=1_000_000 + SESSION_SECONDS - 1)
    assert not valid_session("s1", tok, now=1_000_000 + SESSION_SECONDS + 1)  # expired
    assert not valid_session("s2", tok, now=1_000_000)  # ADMIN_TOKEN rotated -> old sessions die


def test_admin_login_closed_and_rate_limited(indexed, llm):
    indexed.ADMIN_TOKEN = ""
    with TestClient(create_app(indexed, embedder=HashEmbedder(), llm=llm)) as c:
        assert c.post("/api/admin/login", json={"password": ""}).status_code == 401  # closed admin never lets anyone in
        codes = [c.post("/api/admin/login", json={"password": "x"}).status_code for _ in range(7)]
    assert codes[:4] == [401] * 4 and codes[4] == 429  # 1 earlier call + 4 = the 5/min budget
