"""Embedding wrapper. e5 prefixes ("query: " / "passage: ") are added here, callers pass raw text."""
from typing import Protocol


class Embedder(Protocol):
    def embed_query(self, text: str) -> list[float]: ...
    def embed_passages(self, texts: list[str]) -> list[list[float]]: ...


def prefixes(model_name: str) -> tuple[str, str]:
    """Only e5 models were trained with "query: " / "passage: "; bge-m3 and others take raw text."""
    return ("query: ", "passage: ") if "e5" in model_name.lower() else ("", "")


class E5Embedder:
    def __init__(self, model_name: str):
        from sentence_transformers import (
            SentenceTransformer,  # heavy import, only when really used
        )

        self._m = SentenceTransformer(model_name)
        self._qp, self._pp = prefixes(model_name)

    def embed_query(self, text: str) -> list[float]:
        return self._m.encode(self._qp + text, normalize_embeddings=True).tolist()

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return self._m.encode([self._pp + t for t in texts], normalize_embeddings=True, batch_size=16).tolist()


class HFEmbedder:
    """Same model as the index, via own HF Space or HF Inference API, for low-RAM hosts (STB). Index is built locally."""

    URL = "https://router.huggingface.co/hf-inference/models/{model}/pipeline/feature-extraction"

    def __init__(self, model_name: str, token: str, timeout_s: float = 90, url: str = ""):
        import httpx

        # url = own HF Space (".../gradio_api/call/embed"); empty = paid HF Inference API.
        # 90 s covers a sleeping Space waking up.
        self._url = url or self.URL.format(model=model_name)
        self._qp, self._pp = prefixes(model_name)
        self._c = httpx.Client(headers={"Authorization": f"Bearer {token}"}, timeout=timeout_s)

    def _gradio(self, texts: list[str]) -> list[list[float]]:
        """Gradio API: POST returns an event_id, GET streams SSE ending in `event: complete` / `data: [result]`."""
        import json

        r = self._c.post(self._url, json={"data": [texts]})
        r.raise_for_status()
        r = self._c.get(f"{self._url}/{r.json()['event_id']}")
        r.raise_for_status()
        event = ""
        for line in r.text.splitlines():
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:") and event == "complete":
                return json.loads(line[5:])[0]
        raise RuntimeError(f"embedding Space gagal (event={event or 'kosong'})")

    def _embed(self, texts: list[str]) -> list[list[float]]:
        if "/gradio_api/" in self._url:
            vecs = self._gradio(texts)
        else:
            r = self._c.post(self._url, json={"inputs": texts, "normalize": True})
            r.raise_for_status()
            vecs = r.json()
        out = []
        for v in vecs:
            n = sum(x * x for x in v) ** 0.5 or 1.0  # re-normalize: cosine index expects unit vectors
            out.append([x / n for x in v])
        return out

    def embed_query(self, text: str) -> list[float]:
        return self._embed([self._qp + text])[0]

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return self._embed([self._pp + t for t in texts])


def get_embedder(s) -> Embedder:
    """EMBED_BACKEND=local (sentence-transformers, default) or hf (Inference API, needs HF_TOKEN)."""
    if s.EMBED_BACKEND == "hf":
        return HFEmbedder(s.EMBED_MODEL, s.HF_TOKEN, url=s.EMBED_URL)
    return E5Embedder(s.EMBED_MODEL)
