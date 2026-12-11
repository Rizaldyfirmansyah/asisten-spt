"""Final k: highest faithfulness; gap < 0.01 -> higher manual accuracy; tie -> lower median latency (SRS §9)."""
import json
import statistics
from pathlib import Path

if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval.common import RESULTS, bootstrap, read_csv, read_jsonl

bootstrap()


def manual_accuracy(rows: list[dict]) -> float:
    """Sum(score) / (2N) * 100."""
    scores = []
    for r in rows:
        v = str(r["skor_manual"]).strip()
        if v not in {"0", "1", "2"}:
            raise ValueError(f"skor_manual belum terisi/tidak valid untuk {r['id']}")
        scores.append(int(v))
    return sum(scores) / (2 * len(scores)) * 100


def try_manual_accuracy(rows: list[dict]) -> float | None:
    """None while the sheet is not fully scored (the SRS only needs it to break a faithfulness tie)."""
    try:
        return manual_accuracy(rows)
    except ValueError:
        return None


def choose_k(stats: dict[int, dict]) -> int:
    top = max(s["faithfulness"] for s in stats.values())
    close = {k: s for k, s in stats.items() if top - s["faithfulness"] < 0.01}
    if len(close) > 1:
        if any(s["manual_accuracy"] is None for s in close.values()):
            raise ValueError("faithfulness seri (selisih < 0,01): isi skor_manual di manual_k*.csv untuk memutuskan k")
        best_acc = max(s["manual_accuracy"] for s in close.values())
        close = {k: s for k, s in close.items() if s["manual_accuracy"] == best_acc}
    return min(close, key=lambda k: close[k]["median_latency_ms"])


def main() -> None:
    chosen = json.loads((RESULTS / "chosen_chunk.json").read_text())
    tau = json.loads((RESULTS / "tau.json").read_text())["tau"]
    stats = {}
    for k in (3, 5):
        ragas = read_csv(RESULTS / f"ragas_k{k}.csv")
        stats[k] = {"faithfulness": statistics.mean(float(r["faithfulness"]) for r in ragas),
                    "answer_relevancy": statistics.mean(float(r["answer_relevancy"]) for r in ragas),
                    "manual_accuracy": try_manual_accuracy(read_csv(RESULTS / f"manual_k{k}.csv")),
                    "median_latency_ms": statistics.median(a["latensi_ms"] for a in read_jsonl(RESULTS / f"answers_k{k}.jsonl"))}
    k = choose_k(stats)
    out = {"TOP_K": k, "CHROMA_COLLECTION": chosen["collection"], "SCORE_THRESHOLD": tau, "metrik": stats[k], "semua_k": stats}
    (RESULTS / "final_config.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"isi .env: TOP_K={k} CHROMA_COLLECTION={chosen['collection']} SCORE_THRESHOLD={tau}")


if __name__ == "__main__":
    main()
