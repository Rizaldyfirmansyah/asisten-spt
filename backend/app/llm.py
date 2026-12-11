"""SRS §5.5. Groq (OpenAI-compatible) + FakeLLMClient for tests. Request/response bodies are never logged."""
import asyncio
from collections.abc import Callable
from typing import Protocol

import httpx


class LLMUnavailable(Exception):
    pass


class LLMClient(Protocol):
    async def generate(self, system: str, messages: list[dict], *, temperature: float, max_tokens: int,
                       timeout_s: int) -> str: ...


class GroqClient:
    URL = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, api_key: str, model: str, url: str = URL, transport: httpx.AsyncBaseTransport | None = None,
                 backoff_s: float = 1.0):
        self.api_key, self.model, self.url, self._transport, self._backoff = api_key, model, url, transport, backoff_s

    async def generate(self, system, messages, *, temperature, max_tokens, timeout_s) -> str:
        if not self.api_key or not self.model:
            raise LLMUnavailable("LLM_API_KEY / LLM_MODEL belum diisi")
        payload = {"model": self.model, "temperature": temperature, "max_tokens": max_tokens,
                   "messages": [{"role": "system", "content": system}, *messages]}
        headers = {"Authorization": f"Bearer {self.api_key}"}
        for attempt in (0, 1):  # 1x retry for timeout/5xx only; 429 and other errors fail at once
            try:
                async with httpx.AsyncClient(timeout=timeout_s, transport=self._transport) as c:
                    r = await c.post(self.url, json=payload, headers=headers)
            except httpx.TimeoutException:
                r = None
            except httpx.HTTPError as e:
                raise LLMUnavailable(type(e).__name__) from None
            if r is not None and r.status_code < 500:
                if r.status_code != 200:
                    raise LLMUnavailable(f"HTTP {r.status_code}")
                try:
                    return r.json()["choices"][0]["message"]["content"]
                except (KeyError, IndexError, ValueError):
                    raise LLMUnavailable("respons tidak dikenali") from None
            if attempt == 0:
                await asyncio.sleep(self._backoff)
        raise LLMUnavailable("timeout/5xx")


class FakeLLMClient:
    """reply: str or callable(system, messages) -> str. fail=True simulates timeout twice."""

    def __init__(self, reply: str | Callable[[str, list[dict]], str] = "1. Buka menu yang sesuai. [S1]", fail: bool = False):
        self.reply, self.fail, self.calls = reply, fail, []

    async def generate(self, system, messages, *, temperature, max_tokens, timeout_s) -> str:
        self.calls.append({"system": system, "messages": messages, "temperature": temperature})
        if self.fail:
            raise LLMUnavailable("fake failure")
        return self.reply(system, messages) if callable(self.reply) else self.reply


def get_llm_client(settings) -> LLMClient:
    if settings.LLM_PROVIDER == "groq":
        return GroqClient(settings.LLM_API_KEY, settings.LLM_MODEL)
    if settings.LLM_PROVIDER == "openai":  # generic OpenAI-compatible API, e.g. deepseek via a gateway
        return GroqClient(settings.LLM_API_KEY, settings.LLM_MODEL, url=settings.LLM_BASE_URL.rstrip("/") + "/chat/completions")
    if settings.LLM_PROVIDER == "fake":
        return FakeLLMClient()
    raise ValueError(f"LLM_PROVIDER '{settings.LLM_PROVIDER}' belum diimplementasikan (groq | openai | fake)")
