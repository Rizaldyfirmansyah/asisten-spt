"""SRS §5.2 character-based chunker."""
import re

STEP = re.compile(r"^\s*(\d+[.)]|\[\s*\d+\s*\])")


def normalize(text: str) -> str:
    text = text.replace("\r\n", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _by_words(text: str, size: int) -> list[str]:
    out, cur = [], ""
    for w in text.split(" "):
        if cur and len(cur) + 1 + len(w) > size:
            out.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}" if cur else w
        while len(cur) > size:  # single word longer than size
            out.append(cur[:size])
            cur = cur[size:]
    return out + ([cur] if cur else [])


def _split_big(par: str, size: int) -> list[str]:
    """Oversized paragraph -> lines (numbered step kept with next line if it fits) -> sentences -> words."""
    lines, merged, i = par.split("\n"), [], 0
    while i < len(lines):
        cur = lines[i]
        if STEP.match(cur) and i + 1 < len(lines) and len(cur) + 1 + len(lines[i + 1]) <= size:
            cur += "\n" + lines[i + 1]
            i += 1
        merged.append(cur)
        i += 1
    out: list[str] = []
    for m in merged:
        if len(m) <= size:
            out.append(m)
            continue
        for s in re.split(r"(?<=[.!?])\s+", m):
            out.extend([s] if len(s) <= size else _by_words(s, size))
    return out


def _tail(prev: str, overlap: int) -> str:
    if len(prev) <= overlap:
        return prev
    t = prev[-overlap:]
    if not prev[-overlap - 1].isspace() and " " in t:  # cut mid-word: drop the partial word
        t = t.split(" ", 1)[1]
    return t


def chunk_text(text: str, size: int) -> list[str]:
    overlap = round(0.15 * size)
    units: list[tuple[str, str]] = []  # (text, separator used before it when appended)
    for par in filter(None, (p.strip() for p in normalize(text).split("\n\n"))):
        parts = [par] if len(par) <= size else _split_big(par, size)
        units += [(p, "\n\n" if j == 0 else "\n") for j, p in enumerate(parts)]
    chunks: list[str] = []
    cur = ""
    for u, sep in units:
        if not cur:
            cur = u
        elif len(cur) + len(sep) + len(u) <= size:
            cur += sep + u
        else:
            chunks.append(cur)
            cur = u
    if cur:
        chunks.append(cur)
    return chunks[:1] + [f"{_tail(chunks[i - 1], overlap)} {chunks[i]}" for i in range(1, len(chunks))]
