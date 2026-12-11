import json

from app import messages
from app.citations import build_sources, check_citations
from app.models import Pesan
from app.prompt import SYSTEM_PROMPT, build_user_message
from app.retriever import RetrievedChunk
from sqlalchemy import select
from sqlalchemy.orm import Session

Q = "Bagaimana cara membuat konsep SPT di Coretax?"


def test_answered_with_sources(client):  # AC-01.1 / BB-01
    r = client.post("/api/chat", json={"question": Q})
    b = r.json()
    assert r.status_code == 200 and b["status"] == "answered" and len(b["sources"]) >= 1
    assert b["sources"][0]["id"] == "D01" and b["sources"][0]["label"] == "S1"
    assert b["top_score"] >= 0.2 and b["latency_ms"] >= 0 and b["message_id"]


def test_empty_question_422(client):  # AC-01.2 / BB-02
    for q in ("", "   "):
        r = client.post("/api/chat", json={"question": q})
        assert r.status_code == 422
        assert r.json() == {"error": {"code": "VALIDATION_ERROR", "message": "Pertanyaan tidak boleh kosong."}}


def test_too_long_422(client):
    r = client.post("/api/chat", json={"question": "a" * 1001})
    assert r.status_code == 422 and r.json()["error"]["message"] == messages.LONG_QUESTION


def test_below_threshold_skips_llm(client):  # F-01 step 6
    client.app.state.deps.settings.SCORE_THRESHOLD = 0.99
    b = client.post("/api/chat", json={"question": "Berapa kurs dolar hari ini?"}).json()
    assert b["status"] == "not_found" and b["answer"] == messages.NOT_FOUND and b["sources"] == []
    assert client.llm.calls == []


def test_llm_refusal_is_not_found(client):  # AC-03.1 / BB-03
    client.llm.reply = "Maaf, informasi tersebut tidak ditemukan pada sumber resmi yang menjadi acuan asisten ini."
    b = client.post("/api/chat", json={"question": Q}).json()
    assert b["status"] == "not_found" and b["sources"] == []


def test_invalid_citation_gives_warning(client):
    client.llm.reply = "Jawaban tanpa penanda sumber."
    b = client.post("/api/chat", json={"question": Q}).json()
    assert b["status"] == "warning" and b["answer"].endswith(messages.CITATION_WARNING)
    assert {s["id"] for s in b["sources"]} >= {"D01"}
    client.llm.reply = "Rujukan di luar rentang [S9]."
    assert client.post("/api/chat", json={"question": Q}).json()["status"] == "warning"


def test_llm_down_503_keeps_user_message(client):  # AC-01.3 / BB-10
    client.llm.fail = True
    r = client.post("/api/chat", json={"question": Q})
    assert r.status_code == 503
    assert r.json() == {"error": {"code": "LLM_UNAVAILABLE", "message": messages.SERVICE_ERROR}}
    with Session(client.app.state.engine) as db:
        rows = db.scalars(select(Pesan)).all()
    assert [m.peran for m in rows] == ["user"]


def test_masking_before_llm_and_storage(client):  # AC-06.1 / BB-04
    q = "NIK saya 3201234567890001 dan email budi.s@gmail.com, cara membuat konsep SPT?"
    b = client.post("/api/chat", json={"question": q}).json()
    assert b["masked"] is True
    sent = json.dumps(client.llm.calls[-1])
    assert "3201234567890001" not in sent and "budi.s@gmail.com" not in sent
    with Session(client.app.state.engine) as db:
        stored = " ".join(m.isi_tersamar for m in db.scalars(select(Pesan)))
    assert "3201234567890001" not in stored and "budi.s" not in stored and "[NIK/NPWP DISAMARKAN]" in stored


def test_no_raw_question_in_logs(client, caplog):
    with caplog.at_level("DEBUG"):
        client.post("/api/chat", json={"question": "NIK 3201234567890001 konsep SPT"})
    assert "3201234567890001" not in caplog.text


def test_history_keeps_only_last_three_pairs(client):  # AC-08.1 (4th gets 3 pairs; 5th drops the oldest)
    sid = None
    for i in range(5):
        b = client.post("/api/chat", json={"question": f"{Q} giliran {i}", "session_id": sid}).json()
        sid = b["session_id"]
    msgs = client.llm.calls[-1]["messages"]
    assert len(msgs) == 7 and [m["role"] for m in msgs] == ["user", "assistant"] * 3 + ["user"]
    assert "KONTEKS" not in msgs[0]["content"] and "KONTEKS" in msgs[-1]["content"]
    assert "giliran 0" not in json.dumps(msgs) and "giliran 1" in msgs[0]["content"]


def test_history_excludes_not_found(client):
    sid = client.post("/api/chat", json={"question": Q}).json()["session_id"]
    client.llm.reply = "Maaf, informasi tersebut tidak ditemukan pada sumber resmi."
    client.post("/api/chat", json={"question": "pertanyaan lain konsep", "session_id": sid})
    client.llm.reply = "ok [S1]"
    client.post("/api/chat", json={"question": Q, "session_id": sid})
    assert len(client.llm.calls[-1]["messages"]) == 3  # one answered pair + current


def test_invalid_session_id_replaced(client):
    b = client.post("/api/chat", json={"question": Q, "session_id": "bukan-uuid"}).json()
    assert b["session_id"] != "bukan-uuid" and len(b["session_id"]) == 36


def test_temperature_and_system_prompt_locked(client):
    client.post("/api/chat", json={"question": Q})
    call = client.llm.calls[-1]
    assert call["temperature"] == 0.1 and call["system"] == SYSTEM_PROMPT


def test_citation_helpers():
    assert check_citations("a [S1] b [S2] c [S1]", 2) == (True, [1, 2])
    assert check_citations("tanpa", 2) == (False, [])
    assert check_citations("[S3]", 2)[0] is False
    ch = [RetrievedChunk(f"c{i}", "t", 0.9, {"sumber_id": d, "judul": d, "url": "u", "tanggal_akses": "x"})
          for i, d in enumerate(["D01", "D02", "D01"], 1)]
    assert [(s["id"], s["label"]) for s in build_sources(ch, [3, 2, 1])] == [("D01", "S3"), ("D02", "S2")]


def test_prompt_builder_with_and_without_step():
    ch = [RetrievedChunk("c1", "isi chunk", 0.9, {"judul": "J", "url": "U"})]
    plain = build_user_message(ch, "tanya")
    assert plain == "KONTEKS:\n[S1] Judul: J | URL: U\nisi chunk\n\nPERTANYAAN:\ntanya"
    with_step = build_user_message(ch, "tanya", (3, "Judul Langkah", "isi langkah"))
    assert "LANGKAH AKTIF:\nLangkah 3: Judul Langkah\nisi langkah" in with_step


def test_is_refusal_only_when_phrase_opens_the_answer():
    from app.pipeline import is_refusal

    assert is_refusal("Maaf, informasi tersebut tidak ditemukan pada sumber resmi yang menjadi acuan asisten ini.")
    assert is_refusal("Maaf, informasi tersebut tidak ditemukan pada sumber resmi. [S1] hanya menyebut X.")
    cited = "Tanggal BPE adalah tanggal SPT diterima sistem DJP [S1]. " + "x" * 200 + " Jika informasi tidak ditemukan pada sumber resmi, hubungi Kring Pajak."
    assert not is_refusal(cited)


def test_bm25_ranks_exact_terms_and_ignores_stopwords():
    from app.retriever import BM25, tokenize

    assert tokenize("Bagaimana cara BPE dan kode otorisasi?") == ["cara", "bpe", "kode", "otorisasi"]
    bm = BM25(["a", "b", "c"], ["kode otorisasi DJP untuk tanda tangan", "laporan SPT tahunan karyawan", "aktivasi akun Coretax"])
    assert bm.top("kode otorisasi", 3)[0] == "a" and bm.top("zzz tidak ada", 3) == []


def test_hybrid_adds_lexical_hits_and_keeps_dense_score_as_tau_signal(indexed, monkeypatch):
    from app.embeddings import E5Embedder  # noqa: F401  (import check only)
    from app.retriever import Retriever
    from tests.fakes import HashEmbedder

    emb = HashEmbedder()
    dense = Retriever(emb, indexed.CHROMA_DIR, "dense", pool=1)
    hybrid = Retriever(emb, indexed.CHROMA_DIR, "hybrid", pool=1)
    q = "Bagaimana cara membuat konsep SPT di Coretax?"
    d, h = dense.retrieve(q, 2, "spt_c800"), hybrid.retrieve(q, 2, "spt_c800")
    assert len(h) == 2 and {c.id for c in h} <= {c.id for c in dense.retrieve(q, 10, "spt_c800")}
    assert max(c.score for c in h) == d[0].score  # best dense cosine always survives fusion


def test_smalltalk_reply_only_for_pure_greeting_or_thanks():
    from app import messages
    from app.pipeline import smalltalk_reply

    assert smalltalk_reply("Halo kak!") == messages.GREETING
    assert smalltalk_reply("selamat pagi") == messages.GREETING
    assert smalltalk_reply("makasih ya") == messages.THANKS
    assert smalltalk_reply("oke terima kasih banyak") == messages.THANKS
    assert smalltalk_reply("halo, cara lapor SPT gimana?") is None  # has a real question -> RAG
    assert smalltalk_reply("saya mau lapor tapi bingung") is None


def test_greeting_is_answered_without_retrieval_or_llm(client):
    before = len(client.llm.calls)
    b = client.post("/api/chat", json={"question": "halo"}).json()
    assert b["status"] == "answered" and b["sources"] == [] and "Asisten SPT Coretax" in b["answer"]
    assert len(client.llm.calls) == before
