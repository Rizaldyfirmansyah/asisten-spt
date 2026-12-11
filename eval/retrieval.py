"""Hit Rate@k and MRR@k per chunk size (SRS §9). Uses the 55 in-scope golden questions."""
from pathlib import Path

if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval.common import (
    RESULTS,
    ROOT,
    bootstrap,
    first_relevant_rank,
    hit,
    in_scope,
    read_csv,
    rr,
    write_csv,
)

bootstrap()

SIZES, KS = (500, 800, 1200), (3, 5)


def evaluate(golden: list[dict], retriever, sizes=SIZES, ks=KS) -> tuple[list[dict], list[dict]]:
    qs = [g for g in golden if in_scope(g)]
    summary, detail = [], []
    for size in sizes:
        ranks = {q["id"]: first_relevant_rank(retriever.retrieve(q["pertanyaan"], max(ks), f"spt_c{size}"), q) for q in qs}
        for k in ks:
            summary.append({"size": size, "k": k, "hit_rate": round(sum(hit(r, k) for r in ranks.values()) / len(qs), 4),
                            "mrr": round(sum(rr(r, k) for r in ranks.values()) / len(qs), 4)})
            detail += [{"id": i, "size": size, "k": k, "rank": r, "hit": hit(r, k), "rr": round(rr(r, k), 4)}
                       for i, r in ranks.items()]
    return summary, detail


def main() -> None:
    from app.config import get_settings
    from app.embeddings import E5Embedder
    from app.retriever import Retriever

    s = get_settings()
    summary, detail = evaluate(read_csv(ROOT / "eval" / "golden_set.csv"), Retriever(E5Embedder(s.EMBED_MODEL), s.CHROMA_DIR, s.RETRIEVAL_MODE))
    write_csv(RESULTS / "retrieval_summary.csv", summary)
    write_csv(RESULTS / "retrieval_detail.csv", detail)
    for r in summary:
        print(r)


if __name__ == "__main__":
    main()
