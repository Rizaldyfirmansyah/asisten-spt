import hashlib
import math
import re


class HashEmbedder:
    """Deterministic bag-of-words embedder: similar wording -> higher cosine. No model download."""

    DIM = 512

    def _vec(self, text: str) -> list[float]:
        v = [0.0] * self.DIM
        for w in re.findall(r"\w+", text.lower()):
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % self.DIM] += 1.0
        n = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / n for x in v]

    def embed_query(self, text):
        return self._vec(text)

    def embed_passages(self, texts):
        return [self._vec(t) for t in texts]
