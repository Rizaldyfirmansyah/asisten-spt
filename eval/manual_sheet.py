"""Sheets for manual scoring, rubric 0/1/2 (proposal Table 3.9). K7: 2 if not_found else 0 (pre-filled)."""
from pathlib import Path

if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval.common import RESULTS, bootstrap, read_jsonl, write_csv

bootstrap()

FIELDS = ["id", "kategori", "pertanyaan", "jawaban_acuan", "jawaban", "status", "skor_manual"]


def make_sheet(answers: list[dict]) -> list[dict]:
    return [{"id": a["id"], "kategori": a["kategori"], "pertanyaan": a["pertanyaan"], "jawaban_acuan": a["jawaban_acuan"],
             "jawaban": a["jawaban"], "status": a["status"],
             "skor_manual": (2 if a["status"] == "not_found" else 0) if a["kategori"] == "K7" else ""} for a in answers]


def main() -> None:
    for k in (3, 5):
        write_csv(RESULTS / f"manual_k{k}.csv", make_sheet(read_jsonl(RESULTS / f"answers_k{k}.jsonl")), FIELDS)
    print("isi kolom skor_manual (0/1/2) di eval/results/manual_k3.csv dan manual_k5.csv")


if __name__ == "__main__":
    main()
