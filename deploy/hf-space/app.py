"""Embedding-only endpoint for a free Hugging Face Space (Gradio SDK on ZeroGPU; Docker Spaces are paid).
Gradio API "embed": POST /gradio_api/call/embed {"data": [[texts...]]} -> event_id, then GET .../embed/<id> (SSE).
backend HFEmbedder speaks this when EMBED_URL ends in /gradio_api/call/embed. Model runs on CPU; no GPU quota used."""
import gradio as gr
import spaces  # preinstalled on ZeroGPU Spaces
from sentence_transformers import SentenceTransformer

MODEL = "intfloat/multilingual-e5-base"  # locked by SRS; must match the model that built the Chroma index
m = SentenceTransformer(MODEL, device="cpu")


def embed(texts: list[str]) -> list[list[float]]:
    """Caller adds the "query: " / "passage: " prefix. Unit-normalized, max 64 texts per call."""
    return m.encode(texts[:64], normalize_embeddings=True).tolist()


@spaces.GPU
def _unused_gpu() -> None:
    """ZeroGPU refuses to start without one @spaces.GPU function; never called."""


with gr.Blocks() as demo:
    gr.Markdown(f"Embedding API `embed` ({MODEL})")
    gr.api(embed, api_name="embed")

demo.launch()
