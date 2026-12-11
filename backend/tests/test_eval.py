
import pytest
from app.llm import FakeLLMClient
from app.pipeline import Deps
from app.retriever import Retriever

from eval import (
    answers,
    calibrate,
    latency,
    manual_sheet,
    ragas_eval,
    retrieval,
    select_chunk,
    select_k,
)
from eval.common import hit, is_relevant, percentile, rr
from indexing.build_index import build
from tests.fakes import HashEmbedder

QUOTE = "Pilih Konsep SPT dan tekan tombol Buat Konsep SPT"


def test_is_relevant_definition():
    text = "x. 2. Pilih Konsep SPT dan tekan tombol Buat Konsep SPT. y"
    assert is_relevant("D01", text, "D01", QUOTE)  # contained (normalized)
    assert not is_relevant("D02", text, "D01", QUOTE)  # wrong document
    assert is_relevant("D01", "pilih konsep spt tekan tombol buat konsep spt", "D01", QUOTE)  # >=60% tokens
    assert not is_relevant("D01", "tidak ada hubungan sama sekali", "D01", QUOTE)


def test_metric_formulas():
    assert [hit(r, 3) for r in (0, 1, 3, 4)] == [0, 1, 1, 0]
    assert [rr(r, 5) for r in (0, 1, 2, 6)] == [0.0, 1.0, 0.5, 0.0]
    assert percentile(list(range(1, 11)), 0.9) == 9


@pytest.fixture
def golden():
    base = {"jawaban_acuan": "a", "sumber_id": "D01", "kutipan_bukti": QUOTE, "dalam_cakupan": "1", "kategori": "K2"}
    rows = [{**base, "id": f"Q0{i}", "pertanyaan": f"Bagaimana cara membuat konsep SPT di Coretax? {i}"} for i in range(1, 5)]
    rows.append({**base, "id": "Q60", "kategori": "K7", "pertanyaan": "Berapa kurs dolar hari ini?", "sumber_id": "", "kutipan_bukti": "", "dalam_cakupan": "0"})
    return rows


@pytest.fixture
def retriever(settings, repo):
    for size in (500, 800, 1200):
        build(size, csv_path=repo / "data" / "sumber.csv", src_dir=repo / "data" / "sumber", chroma_dir=settings.CHROMA_DIR,
              embedder=HashEmbedder(), report_path=repo / "r.csv")
    return Retriever(HashEmbedder(), settings.CHROMA_DIR)


def test_retrieval_evaluate_and_select_chunk(golden, retriever):
    summary, detail = retrieval.evaluate(golden, retriever)
    assert len(summary) == 6 and all(r["hit_rate"] == 1.0 for r in summary)  # 4 in-scope rows only
    assert {d["id"] for d in detail} == {"Q01", "Q02", "Q03", "Q04"}
    assert select_chunk.choose(summary)["size"] in (500, 800, 1200)


def test_select_chunk_rules():
    s = [{"size": 500, "k": 5, "hit_rate": 0.8, "mrr": 0.5}, {"size": 800, "k": 5, "hit_rate": 0.9, "mrr": 0.4},
         {"size": 1200, "k": 5, "hit_rate": 0.9, "mrr": 0.6}, {"size": 500, "k": 3, "hit_rate": 1.0, "mrr": 1.0}]
    assert select_chunk.choose(s) == {"size": 1200, "collection": "spt_c1200", "hit_rate_at_5": 0.9, "mrr_at_5": 0.6}


def test_choose_tau_balanced_accuracy_and_tie():
    scores = [0.9, 0.85, 0.8, 0.5, 0.45, 0.4]
    out = calibrate.choose_tau(scores, [True, True, True, False, False, False])
    assert out["tau"] == 0.65 and out["tpr"] == 1.0 and out["tnr"] == 1.0 and len(out["kandidat"]) == 5
    # tie between candidates -> lowest tau: the overlapping point makes 0.55 and 0.75 equal? check lowest wins
    out2 = calibrate.choose_tau([0.9, 0.6, 0.5, 0.3], [True, False, True, False])
    best = max(r["balanced_accuracy"] for r in out2["kandidat"])
    assert out2["tau"] == min(r["tau"] for r in out2["kandidat"] if r["balanced_accuracy"] == best)
    with pytest.raises(ValueError):
        calibrate.choose_tau([0.5, 0.6], [True, True])


def test_top_scores(retriever):
    s = calibrate.top_scores([{"pertanyaan": "konsep SPT Coretax"}, {"pertanyaan": "zzz qqq"}], retriever, "spt_c800")
    assert s[0] > s[1] >= 0.0


async def test_answers_manual_latency_select_k_flow(golden, retriever, settings):
    settings.SCORE_THRESHOLD = 0.3
    res = {}
    for k in (3, 5):
        s = settings.model_copy(update={"TOP_K": k})
        deps = Deps(s, None, HashEmbedder(), retriever, FakeLLMClient("Buat konsep lewat menu. [S1]"))
        res[k] = await answers.generate(golden, deps)
        assert [r["status"] for r in res[k]][-1] == "not_found"  # K7 refused by threshold
    a = res[5]
    assert a[0]["status"] == "answered" and a[0]["konteks"] and a[0]["dalam_cakupan"] == 1
    sheet = manual_sheet.make_sheet(a)
    assert sheet[-1]["skor_manual"] == 2 and sheet[0]["skor_manual"] == ""
    with pytest.raises(ValueError, match="belum terisi"):
        select_k.manual_accuracy(sheet)
    for r in sheet[:-1]:
        r["skor_manual"] = 2
    assert select_k.manual_accuracy(sheet) == 100.0
    assert latency.summarize(a)["memenuhi_target_10s"] is True
    samples = ragas_eval.prepare_samples(a)
    assert len(samples) == 4 and set(samples[0]) == {"id", "user_input", "response", "retrieved_contexts"}


def test_choose_k_rules():
    base = {"answer_relevancy": 0.8}
    st = lambda f, m, l: {**base, "faithfulness": f, "manual_accuracy": m, "median_latency_ms": l}
    assert select_k.choose_k({3: st(0.80, 90, 5000), 5: st(0.90, 80, 6000)}) == 5  # clear faithfulness winner
    assert select_k.choose_k({3: st(0.895, 90, 5000), 5: st(0.90, 80, 6000)}) == 3  # gap < 0.01 -> manual accuracy
    assert select_k.choose_k({3: st(0.90, 80, 7000), 5: st(0.90, 80, 6000)}) == 5  # tie -> lower latency


def test_fill_nan_retries_only_failed_rows_and_never_zero_fills():
    nan = float("nan")
    samples = [{"id": "Q1"}, {"id": "Q2"}, {"id": "Q3"}]
    rows = [{"id": "Q1", "faithfulness": 1.0, "answer_relevancy": 0.9},
            {"id": "Q2", "faithfulness": nan, "answer_relevancy": 0.5},
            {"id": "Q3", "faithfulness": nan, "answer_relevancy": nan}]
    calls = []

    def rerun(todo):
        calls.append([s["id"] for s in todo])
        return [{"id": s["id"], "faithfulness": 0.4 if s["id"] == "Q2" else nan, "answer_relevancy": 0.7} for s in todo]

    out = ragas_eval.fill_nan(samples, rows, rerun)
    assert calls == [["Q2", "Q3"], ["Q3"]]
    assert out[1]["faithfulness"] == 0.4 and out[1]["answer_relevancy"] == 0.5
    assert out[2]["answer_relevancy"] == 0.7 and out[2]["faithfulness"] != out[2]["faithfulness"]
    assert ragas_eval.mean_ok(out, "faithfulness") == (0.7, 1)


def test_openai_provider_builds_generic_client():
    from app.config import Settings
    from app.llm import GroqClient, get_llm_client

    c = get_llm_client(Settings(LLM_PROVIDER="openai", LLM_BASE_URL="https://x.example/v1/", LLM_MODEL="m", LLM_API_KEY="k"))
    assert isinstance(c, GroqClient) and c.url == "https://x.example/v1/chat/completions"


def test_choose_k_does_not_need_manual_scores_without_a_faithfulness_tie():
    base = {"answer_relevancy": 0.5}
    st = lambda f, m, l: {**base, "faithfulness": f, "manual_accuracy": m, "median_latency_ms": l}
    assert select_k.choose_k({3: st(0.45, None, 5000), 5: st(0.51, None, 6000)}) == 5
    with pytest.raises(ValueError):
        select_k.choose_k({3: st(0.505, None, 5000), 5: st(0.51, None, 6000)})
