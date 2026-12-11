"""SRS §5.4 citation validation and F-02 source mapping."""
import re

from app.retriever import RetrievedChunk

_CITE = re.compile(r"\[S(\d+)\]")


def check_citations(answer: str, n_context: int) -> tuple[bool, list[int]]:
    """Return (valid, cited numbers in order of first appearance)."""
    nums = list(dict.fromkeys(int(m) for m in _CITE.findall(answer)))
    return bool(nums) and all(1 <= n <= n_context for n in nums), nums


def build_sources(chunks: list[RetrievedChunk], numbers: list[int]) -> list[dict]:
    """One source per document, in order of first marker; label follows the context number."""
    out: dict[str, dict] = {}
    for n in numbers:
        m = chunks[n - 1].metadata
        out.setdefault(m["sumber_id"], {"label": f"S{n}", "id": m["sumber_id"], "title": m["judul"], "url": m["url"],
                                        "accessed": m["tanggal_akses"]})
    return list(out.values())
