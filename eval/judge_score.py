"""Provisional AI scoring with the 0/1/2 rubric (same as the manual sheet). NOT a replacement for the human score:
use it only to iterate quickly, after checking its agreement with the human scores (agreement()).

Usage: python eval/judge_score.py <answers.jsonl> <out.csv>      (judge = JUDGE_* in .env.eval)
       python eval/judge_score.py --agree <answers.jsonl> <human_manual.csv>   (judge vs human on the same answers)
"""
import asyncio
import csv
import re
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval.common import bootstrap, read_jsonl

bootstrap()

PROMPT = """Kamu menilai jawaban sebuah asisten terhadap jawaban acuan dari dokumen resmi.
Beri skor:
2 = inti jawaban acuan ada dan tidak ada yang salah. Jawaban lebih panjang atau beda gaya boleh, asal benar.
1 = sebagian benar atau tidak lengkap; atau benar tetapi ada satu fakta yang salah; atau benar tetapi ada kalimat "Maaf, informasi tidak ditemukan" yang bertentangan.
0 = salah atau menyesatkan (angka, tanggal, ya/tidak berlawanan), atau menolak menjawab padahal acuan punya jawaban, atau tidak nyambung.
Jika ragu antara dua skor, pilih yang lebih rendah. Balas HANYA satu angka: 0, 1, atau 2.

PERTANYAAN: {q}
JAWABAN ACUAN: {ref}
JAWABAN ASISTEN: {ans}
SKOR:"""


def parse(text: str) -> int | None:
    m = re.search(r"[012]", text or "")
    return int(m.group()) if m else None


async def score_all(rows: list[dict]) -> dict[str, int | None]:
    from app.llm import GroqClient

    from eval.ragas_eval import load_env_eval

    env = load_env_eval()
    llm = GroqClient(env["JUDGE_API_KEY"], env["JUDGE_MODEL"], url=env["JUDGE_BASE_URL"].rstrip("/") + "/chat/completions")
    out: dict[str, int | None] = {}
    for r in rows:
        msg = [{"role": "user", "content": PROMPT.format(q=r["pertanyaan"], ref=" ".join(r["jawaban_acuan"].split()), ans=" ".join(r["jawaban"].split()))}]
        val = None
        for _ in range(4):  # the free gateway drops requests now and then
            try:
                val = parse(await llm.generate("Kamu penilai yang teliti dan konsisten.", msg, temperature=0, max_tokens=20, timeout_s=60))
                break
            except Exception:
                await asyncio.sleep(10)
        out[r["id"]] = val
    return out


def agreement(ai: dict[str, int], human: dict[str, int]) -> dict:
    ids = [i for i in human if ai.get(i) is not None]
    exact = sum(ai[i] == human[i] for i in ids) / len(ids)
    within1 = sum(abs(ai[i] - human[i]) <= 1 for i in ids) / len(ids)
    # Cohen's kappa (unweighted)
    labs = (0, 1, 2)
    po = exact
    pe = sum((sum(ai[i] == c for i in ids) / len(ids)) * (sum(human[i] == c for i in ids) / len(ids)) for c in labs)
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
    bias = sum(ai[i] - human[i] for i in ids) / len(ids)
    return {"n": len(ids), "exact": round(exact, 3), "within1": round(within1, 3), "kappa": round(kappa, 3), "ai_minus_human_mean": round(bias, 3)}


def main() -> None:
    args = sys.argv[1:]
    agree = bool(args and args[0] == "--agree")
    if agree:
        args = args[1:]
    answers = [a for a in read_jsonl(Path(args[0])) if a["dalam_cakupan"] == 1]
    scores = asyncio.run(score_all(answers))
    if agree:
        human = {r["id"]: int(r["skor_manual"]) for r in csv.DictReader(open(args[1], encoding="utf-8")) if r["skor_manual"].strip() in {"0", "1", "2"} and r["kategori"] != "K7"}
        print(agreement({k: v for k, v in scores.items() if v is not None}, human))
        return
    with open(args[1], "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "skor_ai"])
        w.writerows(scores.items())
    vals = [v for v in scores.values() if v is not None]
    print(f"n={len(vals)} gagal={len(scores) - len(vals)} akurasi_dalam_cakupan={sum(vals) / (2 * len(vals)) * 100:.1f}% sebaran={ {i: vals.count(i) for i in (0, 1, 2)} }")


if __name__ == "__main__":
    main()
