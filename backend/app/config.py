from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]  # repo root (asisten-spt/)


class Settings(BaseSettings):
    """SRS §5.1. TEMPERATURE, EMBED_MODEL, HISTORY_TURNS are locked."""

    model_config = SettingsConfigDict(env_file=(ROOT / ".env", ROOT / "backend" / ".env"), extra="ignore")

    LLM_PROVIDER: str = "groq"
    LLM_MODEL: str = ""
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = ""  # only for LLM_PROVIDER=openai (any OpenAI-compatible API)
    LLM_TIMEOUT_S: int = 30
    TEMPERATURE: float = 0.1
    MAX_ANSWER_TOKENS: int = 800
    EMBED_MODEL: str = "intfloat/multilingual-e5-base"
    EMBED_BACKEND: str = "local"  # "hf" = same model via Hugging Face Inference API (low-RAM hosts)
    HF_TOKEN: str = ""
    EMBED_URL: str = ""  # own HF Space: https://<user>-e5-embed.hf.space/gradio_api/call/embed; empty = HF Inference API
    CHROMA_DIR: str = "./storage/chroma"
    CHROMA_COLLECTION: str = "spt_c800"
    TOP_K: int = 5
    RETRIEVAL_MODE: str = "dense"  # "dense" (SRS F-01) | "hybrid" (dense + BM25, reciprocal rank fusion)
    SCORE_THRESHOLD: float = 0.80  # placeholder until eval/calibrate.py
    SQLITE_PATH: str = "./storage/app.db"
    MAX_QUESTION_CHARS: int = 1000
    HISTORY_TURNS: int = 3
    RATE_LIMIT_PER_MIN: int = 20
    ADMIN_TOKEN: str = ""
    CORS_ORIGINS: str = "http://localhost:5173"

    @model_validator(mode="after")
    def _absolute_paths(self):
        # relative paths resolve against the repo root, so API and indexing CLI share one storage/
        for f in ("CHROMA_DIR", "SQLITE_PATH"):
            p = Path(getattr(self, f))
            if not p.is_absolute():
                setattr(self, f, str((ROOT / p).resolve()))
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
