"""Best chunk size = highest Hit@5, tie -> highest MRR@5 (SRS §9)."""
import json
from pathlib import Path

if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval.common import RESULTS, bootstrap, read_csv

bootstrap()


def choose(summary: list[dict]) -> dict:
    at5 = [{"size": int(r["size"]), "hit": float(r["hit_rate"]), "mrr": float(r["mrr"])} for r in summary if int(r["k"]) == 5]
    best = max(at5, key=lambda r: (r["hit"], r["mrr"], -r["size"]))  # remaining tie: smaller size
    return {"size": best["size"], "collection": f"spt_c{best['size']}", "hit_rate_at_5": best["hit"], "mrr_at_5": best["mrr"]}


def main() -> None:
    out = choose(read_csv(RESULTS / "retrieval_summary.csv"))
    (RESULTS / "chosen_chunk.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
