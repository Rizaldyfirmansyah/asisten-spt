"""F-01 steps 4-5. score = 1 - cosine distance. mode="hybrid" fuses the dense ranking with BM25 (reciprocal rank fusion)."""
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

import chromadb
from chromadb.config import Settings as ChromaSettings


def chroma_client(path: str):
    """One factory for every caller: Chroma refuses two clients on one path with different settings."""
    return chromadb.PersistentClient(path=path, settings=ChromaSettings(anonymized_telemetry=False))


@dataclass
class RetrievedChunk:
    id: str
    text: str
    score: float
    metadata: dict


# Fixed a priori (textbook defaults), NOT tuned on the golden set: BM25 k1=1.5 b=0.75, RRF c=60, candidate pool 30.
_STOP = frozenset("""yang dan di ke dari untuk pada dengan itu ini atau apa apakah bagaimana gimana saya aku kita kami anda kamu
adalah akan ada juga sudah belum bisa dapat harus sih dong nggak gak ya kah lah nya jika bila kalau maka agar supaya oleh sebagai
dalam tersebut para sebuah suatu ia dia mereka lebih sangat seperti karena sampai hingga tapi tetapi namun serta lalu kemudian setelah
sebelum saat ketika masih hanya cuma pun the of and to in""".split())
_RRF_C, _BM25_K1, _BM25_B, POOL = 60, 1.5, 0.75, 30


def tokenize(text: str) -> list[str]:
    return [w for w in re.findall(r"\w+", text.lower()) if len(w) > 1 and w not in _STOP]


class BM25:
    """Okapi BM25 over one collection, built in memory (the corpus is a few thousand chunks)."""

    def __init__(self, ids: list[str], docs: list[str]):
        self.ids = ids
        toks = [tokenize(d) for d in docs]
        self.len = [len(t) for t in toks]
        self.avg = sum(self.len) / max(len(toks), 1) or 1.0
        self.post: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for i, t in enumerate(toks):
            for w, n in Counter(t).items():
                self.post[w].append((i, n))
        self.n = len(toks)

    def top(self, query: str, n: int) -> list[str]:
        scores: dict[int, float] = defaultdict(float)
        for w in set(tokenize(query)):
            plist = self.post.get(w)
            if not plist:
                continue
            idf = math.log(1 + (self.n - len(plist) + 0.5) / (len(plist) + 0.5))
            for i, tf in plist:
                scores[i] += idf * tf * (_BM25_K1 + 1) / (tf + _BM25_K1 * (1 - _BM25_B + _BM25_B * self.len[i] / self.avg))
        return [self.ids[i] for i, _ in sorted(scores.items(), key=lambda x: -x[1])[:n]]


class Retriever:
    def __init__(self, embedder, chroma_dir: str, mode: str = "dense", pool: int = POOL):
        self.embedder = embedder
        self.client = chroma_client(chroma_dir)
        self.mode, self.pool = mode, pool
        self._bm25: dict[str, BM25] = {}

    def _col(self, name: str):
        try:
            return self.client.get_collection(name)
        except Exception:  # collection not built yet
            return None

    def count(self, collection: str) -> int:
        col = self._col(collection)
        return col.count() if col else 0

    def retrieve(self, question: str, k: int, collection: str) -> list[RetrievedChunk]:
        col = self._col(collection)
        if col is None or col.count() == 0:
            return []
        n = min(max(k, self.pool) if self.mode == "hybrid" else k, col.count())
        res = col.query(query_embeddings=[self.embedder.embed_query(question)], n_results=n,
                        include=["documents", "metadatas", "distances"])
        dense = [RetrievedChunk(i, d, 1 - dist, m) for i, d, m, dist in
                 zip(res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0])]
        dense.sort(key=lambda c: c.score, reverse=True)
        return dense[:k] if self.mode != "hybrid" else self._fuse(question, col, collection, dense, k)

    def _fuse(self, question: str, col, collection: str, dense: list[RetrievedChunk], k: int) -> list[RetrievedChunk]:
        """Reciprocal rank fusion of the dense ranking and BM25. `score` stays the dense cosine (floor = weakest dense
        candidate for chunks only BM25 found), so the tau refusal threshold keeps its meaning."""
        if collection not in self._bm25:
            allc = col.get(include=["documents"])
            self._bm25[collection] = BM25(allc["ids"], allc["documents"])
        lexical = self._bm25[collection].top(question, self.pool)
        by_id = {c.id: c for c in dense}
        floor = dense[-1].score
        rrf: dict[str, float] = defaultdict(float)
        for rank, c in enumerate(dense):
            rrf[c.id] += 1 / (_RRF_C + rank + 1)
        for rank, cid in enumerate(lexical):
            rrf[cid] += 1 / (_RRF_C + rank + 1)
        missing = [cid for cid in rrf if cid not in by_id]
        if missing:
            got = col.get(ids=missing, include=["documents", "metadatas"])
            for cid, d, m in zip(got["ids"], got["documents"], got["metadatas"]):
                by_id[cid] = RetrievedChunk(cid, d, floor, m)
        best = sorted(rrf, key=lambda cid: -rrf[cid])[:k]
        if dense[0].id not in best:  # the top dense hit always stays: it is the tau signal
            best[-1] = dense[0].id
        return [by_id[cid] for cid in best]
