"""Median, mean, p90 latency per k; target median <= 10 s (NF-01)."""
import statistics
from pathlib import Path

if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval.common import RESULTS, bootstrap, percentile, read_jsonl, write_csv

bootstrap()


def summarize(answers: list[dict]) -> dict:
    lat = [a["latensi_ms"] for a in answers]
    med = statistics.median(lat)
    return {"median_ms": med, "mean_ms": round(statistics.mean(lat)), "p90_ms": percentile(lat, 0.9), "memenuhi_target_10s": med <= 10_000}


def main() -> None:
    rows = [{"k": k, **summarize(read_jsonl(RESULTS / f"answers_k{k}.jsonl"))} for k in (3, 5)]
    write_csv(RESULTS / "latency.csv", rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
