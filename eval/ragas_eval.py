"""RAGAS faithfulness + answer_relevancy on the in-scope answers (SRS §9).

Judge LLM/embeddings come from .env.eval (see .env.eval.example). Not-found answers on in-scope questions
are scored as they are. NOTE: the ragas call itself (run_ragas) depends on the installed ragas version and
needs network + a judge LLM; it is the one eval step that tests do not cover.
"""
import os
from pathlib import Path

if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval.common import RESULTS, ROOT, bootstrap, read_jsonl, write_csv

bootstrap()


def prepare_samples(answers: list[dict]) -> list[dict]:
    return [{"id": a["id"], "user_input": a["pertanyaan"], "response": a["jawaban"], "retrieved_contexts": a["konteks"]}
            for a in answers if a["dalam_cakupan"] == 1]


def load_env_eval() -> dict:
    env = {}
    p = ROOT / ".env.eval"
    if p.exists():
        for line in p.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return {**env, **{k: v for k, v in os.environ.items() if k.startswith("JUDGE_")}}


def run_ragas(samples: list[dict], env: dict) -> list[dict]:
    from langchain_huggingface import HuggingFaceEmbeddings
    from langchain_openai import ChatOpenAI
    from ragas import EvaluationDataset, evaluate
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.llms import LangchainLLMWrapper
    from ragas.metrics import AnswerRelevancy, Faithfulness

    llm = LangchainLLMWrapper(ChatOpenAI(model=env["JUDGE_MODEL"], base_url=env.get("JUDGE_BASE_URL"),
                                         api_key=env["JUDGE_API_KEY"], temperature=0))
    emb = LangchainEmbeddingsWrapper(HuggingFaceEmbeddings(model_name=env.get("JUDGE_EMBED_MODEL", "intfloat/multilingual-e5-base")))
    relevancy = AnswerRelevancy()
    relevancy.strictness = 1  # providers such as Groq reject n>1 completions
    ds = EvaluationDataset.from_list([{k: v for k, v in s.items() if k != "id"} for s in samples])
    df = evaluate(ds, metrics=[Faithfulness(), relevancy], llm=llm, embeddings=emb).to_pandas()
    return [{"id": s["id"], "faithfulness": row["faithfulness"], "answer_relevancy": row["answer_relevancy"]}
            for s, (_, row) in zip(samples, df.iterrows())]


METRICS = ("faithfulness", "answer_relevancy")


def _bad(v) -> bool:
    return v is None or v != v  # NaN != NaN


def fill_nan(samples: list[dict], rows: list[dict], rerun, rounds: int = 2) -> list[dict]:
    """A NaN is a judge failure (timeout/parse), not a score: re-score only those samples, up to `rounds` times.
    Whatever is still NaN afterwards stays NaN and is counted openly (never turned into 0)."""
    by_id = {r["id"]: r for r in rows}
    for _ in range(rounds):
        todo = [s for s in samples if any(_bad(by_id[s["id"]][m]) for m in METRICS)]
        if not todo:
            break
        for r in rerun(todo):
            for m in METRICS:
                if _bad(by_id[r["id"]][m]) and not _bad(r[m]):
                    by_id[r["id"]][m] = r[m]
    return [by_id[s["id"]] for s in samples]


def mean_ok(rows: list[dict], metric: str) -> tuple[float, int]:
    ok = [r[metric] for r in rows if not _bad(r[metric])]
    return (sum(ok) / len(ok) if ok else float("nan")), len(rows) - len(ok)


def main() -> None:
    env = load_env_eval()
    for k in (3, 5):
        samples = prepare_samples(read_jsonl(RESULTS / f"answers_k{k}.jsonl"))
        rows = fill_nan(samples, run_ragas(samples, env), lambda todo: run_ragas(todo, env))
        write_csv(RESULTS / f"ragas_k{k}.csv", rows)
        for m in METRICS:
            avg, nan = mean_ok(rows, m)
            print(f"k={k}: {m}={avg:.3f} (NaN tersisa: {nan}/{len(rows)})")


if __name__ == "__main__":
    main()
