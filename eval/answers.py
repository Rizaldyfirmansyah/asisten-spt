"""Run the SAME pipeline as the API (no HTTP) over the golden set for k=3 and k=5 (SRS §9)."""
import asyncio
import json
import os
from pathlib import Path

if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval.common import (
    RESULTS,
    ROOT,
    bootstrap,
    in_scope,
    read_csv,
    read_jsonl,
    write_jsonl,
)

bootstrap()


async def _ask(deps, question: str, tries: int = 20):
    """Eval only: the API never retries a 429 (SRS), but a 60-question batch must outlive Groq's tokens/minute cap."""
    from app.errors import AppError
    from app.pipeline import run_pipeline

    for n in range(tries):
        try:
            return await run_pipeline(deps, question, persist=False)
        except AppError as e:
            if e.code != "LLM_UNAVAILABLE" or n == tries - 1:
                raise
            print(f"  LLM_UNAVAILABLE, tunggu 30 dtk (percobaan {n + 1}/{tries})", flush=True)
            await asyncio.sleep(30)


async def generate(rows: list[dict], deps, path: Path | None = None) -> list[dict]:
    out = read_jsonl(path) if path and path.exists() else []  # resume from checkpoint
    done = {o["id"] for o in out}
    for r in rows:  # sequential on purpose: respects provider rate limits
        if r["id"] in done:
            continue
        res = await _ask(deps, r["pertanyaan"])
        out.append({"id": r["id"], "kategori": r["kategori"], "dalam_cakupan": int(in_scope(r)), "pertanyaan": r["pertanyaan"],
                    "jawaban_acuan": r.get("jawaban_acuan", ""), "jawaban": res.response["answer"], "konteks": res.contexts,
                    "status": res.response["status"], "sumber": res.response["sources"], "latensi_ms": res.response["latency_ms"]})
        if path:
            write_jsonl(path, out)
        print(f"  {r['id']} {res.response['status']}", flush=True)
    return out


def main() -> None:
    from app.config import get_settings
    from app.embeddings import E5Embedder
    from app.llm import get_llm_client
    from app.pipeline import Deps
    from app.retriever import Retriever

    base = get_settings()
    chosen = json.loads((RESULTS / "chosen_chunk.json").read_text())
    tau = json.loads((RESULTS / "tau.json").read_text())["tau"]
    emb = E5Embedder(base.EMBED_MODEL)
    rows = read_csv(ROOT / "eval" / "golden_set.csv")
    for k in tuple(int(x) for x in os.environ.get("EVAL_KS", "3,5").split(",")):
        s = base.model_copy(update={"TOP_K": k, "CHROMA_COLLECTION": chosen["collection"], "SCORE_THRESHOLD": tau})
        deps = Deps(s, None, emb, Retriever(emb, s.CHROMA_DIR, s.RETRIEVAL_MODE), get_llm_client(s))
        path = RESULTS / f"answers_k{k}.jsonl"
        write_jsonl(path, asyncio.run(generate(rows, deps, path)))
        print(f"k={k} selesai")


if __name__ == "__main__":
    main()
