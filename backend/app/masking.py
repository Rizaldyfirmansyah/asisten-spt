"""F-06: PII masking. Runs before embedding, LLM and storage. Order matters (NIK before HP)."""
import re

_RULES = [
    (re.compile(r"(?<!\d)(?:\d[ .\-]?){14,15}\d(?!\d)", re.UNICODE), "[NIK/NPWP DISAMARKAN]"),
    (re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", re.UNICODE), "[EMAIL DISAMARKAN]"),
    (re.compile(r"(?<!\d)(?:\+62|62|0)[ .\-]?8(?:[ .\-]?\d){7,11}(?!\d)", re.UNICODE), "[NO HP DISAMARKAN]"),
]


def mask(text: str) -> tuple[str, bool]:
    """Return (masked_text, masked?)."""
    out = text
    for pattern, repl in _RULES:
        out = pattern.sub(repl, out)
    return out, out != text
