"""Choose tau (SCORE_THRESHOLD) by balanced accuracy on the calibration set (SRS §9)."""
import json
from pathlib import Path

if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval.common import RESULTS, ROOT, bootstrap, in_scope, read_csv

bootstrap()


def choose_tau(scores: list[float], labels: list[bool]) -> dict:
    """Predict in-scope iff score >= tau. Candidates = midpoints between sorted scores. Tie -> lowest tau."""
    pos = [s for s, l in zip(scores, labels) if l]
    neg = [s for s, l in zip(scores, labels) if not l]
    if not pos or not neg:
        raise ValueError("kalibrasi butuh pertanyaan dalam DAN luar cakupan")
    u = sorted(set(scores))
    cands = [(a + b) / 2 for a, b in zip(u, u[1:])]
    if not cands:
        raise ValueError("semua skor sama, tidak ada kandidat tau")
    rows = []
    for t in cands:
        tpr, tnr = sum(s >= t for s in pos) / len(pos), sum(s < t for s in neg) / len(neg)
        rows.append({"tau": round(t, 6), "tpr": round(tpr, 4), "tnr": round(tnr, 4), "balanced_accuracy": round((tpr + tnr) / 2, 4)})
    best = max(rows, key=lambda r: (r["balanced_accuracy"], -r["tau"]))
    return {"tau": best["tau"], "tpr": best["tpr"], "tnr": best["tnr"], "kandidat": rows}


def top_scores(rows: list[dict], retriever, collection: str) -> list[float]:
    """Top score only (independent of k); 0.0 when nothing is retrieved."""
    out = []
    for r in rows:
        found = retriever.retrieve(r["pertanyaan"], 1, collection)
        out.append(found[0].score if found else 0.0)
    return out


def main() -> None:
    from app.config import get_settings
    from app.embeddings import E5Embedder
    from app.retriever import Retriever

    s = get_settings()
    collection = json.loads((RESULTS / "chosen_chunk.json").read_text())["collection"]
    rows = read_csv(ROOT / "eval" / "kalibrasi.csv")
    out = choose_tau(top_scores(rows, Retriever(E5Embedder(s.EMBED_MODEL), s.CHROMA_DIR), collection), [in_scope(r) for r in rows])
    (RESULTS / "tau.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print({k: out[k] for k in ("tau", "tpr", "tnr")})


if __name__ == "__main__":
    main()
