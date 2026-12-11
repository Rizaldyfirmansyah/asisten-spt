"""HFEmbedder without network: fake HTTP transport."""
import httpx

from app.embeddings import HFEmbedder


def test_hf_embedder_prefix_and_normalize():
    seen = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["body"] = req.read().decode()
        return httpx.Response(200, json=[[3.0, 4.0]])

    e = HFEmbedder("intfloat/multilingual-e5-base", "tok")
    e._c = httpx.Client(transport=httpx.MockTransport(handler))
    assert e.embed_query("lapor spt") == [0.6, 0.8]
    assert '"query: lapor spt"' in seen["body"]


def test_hf_embedder_gradio_space():
    def handler(req: httpx.Request) -> httpx.Response:
        if req.method == "POST":
            assert "query: x" in req.read().decode()
            return httpx.Response(200, json={"event_id": "e1"})
        assert req.url.path.endswith("/gradio_api/call/embed/e1")
        return httpx.Response(200, text="event: complete\ndata: [[[0.0, 2.0]]]\n\n")

    e = HFEmbedder("intfloat/multilingual-e5-base", "tok", url="https://u-s.hf.space/gradio_api/call/embed")
    e._c = httpx.Client(transport=httpx.MockTransport(handler))
    assert e.embed_query("x") == [0.0, 1.0]


def test_hf_embedder_no_prefix_for_bge():
    seen = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["body"] = req.read().decode()
        return httpx.Response(200, json=[[1.0, 0.0]])

    e = HFEmbedder("BAAI/bge-m3", "tok")
    e._c = httpx.Client(transport=httpx.MockTransport(handler))
    e.embed_query("lapor spt")
    assert '"lapor spt"' in seen["body"] and "query:" not in seen["body"]
