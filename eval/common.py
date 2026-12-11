"""Shared eval helpers: SRS §8.3 relevance definition and §9 metric formulas."""
import csv
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "eval" / "results"


def bootstrap() -> None:
    """Make `python eval/x.py` work: repo root (eval, indexing) and backend (app) on sys.path."""
    sys.path[:0] = [str(ROOT), str(ROOT / "backend")]


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields or list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")


def in_scope(row: dict) -> bool:
    return str(row["dalam_cakupan"]).strip() == "1"


def norm(text: str) -> str:
    """Lowercase, no punctuation, single spaces."""
    return " ".join(re.sub(r"[^\w\s]", " ", text.lower()).split())


def is_relevant(chunk_sumber_id: str, chunk_text: str, q_sumber_id: str, quote: str) -> bool:
    """Chunk is relevant iff same document AND (normalized quote contained OR >=60% quote tokens present)."""
    if chunk_sumber_id != q_sumber_id:
        return False
    nq, nc = norm(quote), norm(chunk_text)
    if not nq:
        return False
    if nq in nc:
        return True
    tokens, have = nq.split(), set(nc.split())
    return sum(t in have for t in tokens) / len(tokens) >= 0.6


def first_relevant_rank(chunks, q: dict) -> int:
    """1-based rank of first relevant chunk, 0 if none."""
    for i, c in enumerate(chunks, 1):
        if is_relevant(c.metadata["sumber_id"], c.text, q["sumber_id"], q["kutipan_bukti"]):
            return i
    return 0


def hit(rank: int, k: int) -> int:
    return int(0 < rank <= k)


def rr(rank: int, k: int) -> float:
    return 1 / rank if 0 < rank <= k else 0.0


def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile."""
    s = sorted(values)
    return s[math.ceil(p * len(s)) - 1]
