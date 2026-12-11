"""SRS §7 text extraction: PDF (pdfplumber), HTML (bs4+lxml), MD."""
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

_ALLOWED = re.compile(r"[A-Za-z0-9À-ſ.,;:!?'\"()\[\]{}\-–—/%&+=_@#*<>•“”‘’…°$|\\^~`]")
_NOISE = re.compile(r"^\s*(\d+|www\.pajak\.go\.id)\s*$", re.IGNORECASE)


@dataclass
class Extraction:
    pages: list[str]
    broken_pages: list[int] = field(default_factory=list)  # 1-based

    @property
    def text(self) -> str:
        return "\n\n".join(p for i, p in enumerate(self.pages, 1) if i not in self.broken_pages and p.strip())


def is_broken(page: str) -> bool:
    """>20% characters outside Latin letters/digits/common punctuation => needs OCR/manual fix."""
    chars = [c for c in page if not c.isspace()]
    if not chars:
        return False
    return sum(1 for c in chars if not _ALLOWED.match(c)) / len(chars) > 0.20


def strip_boilerplate(pages: list[str]) -> list[str]:
    """Drop lines repeated on >=50% of pages (needs >=3 pages), bare page numbers and www.pajak.go.id."""
    repeated: set[str] = set()
    if len(pages) >= 3:
        counts = Counter(l for p in pages for l in {x.strip() for x in p.split("\n") if x.strip()})
        repeated = {l for l, n in counts.items() if n / len(pages) >= 0.5}
    return ["\n".join(l for l in p.split("\n") if l.strip() not in repeated and not _NOISE.match(l)) for p in pages]


def extract_pdf(path: Path) -> Extraction:
    import pdfplumber

    with pdfplumber.open(path) as pdf:
        raw = [(page.extract_text() or "") for page in pdf.pages]
    return Extraction(strip_boilerplate(raw), [i for i, p in enumerate(raw, 1) if is_broken(p)])


_INLINE = ["span", "a", "strong", "b", "em", "i", "u", "mark", "small", "sup", "sub", "font", "abbr", "cite", "code"]
_SKIP_LINKS = re.compile(r"^\s*(lompat ke isi utama|skip to main content)\s*$", re.IGNORECASE)


def html_to_text(html: str) -> str:
    """Inline tags are unwrapped so that styled letters (drop caps, <span>) do not split words onto separate lines."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "lxml")
    for t in soup(["nav", "header", "footer", "script", "style"]):
        t.decompose()
    for t in soup(_INLINE):
        t.unwrap()
    soup.smooth()  # merge the adjacent text nodes left by unwrap()
    # #faq-content: Coretaxpedia body; its <main> also holds a ~45k-char FAQ category sidebar
    root = soup.find(id="faq-content") or soup.find("main") or soup.find("article") or soup.body or soup
    text = "\n".join(l for l in root.get_text("\n").split("\n") if not _SKIP_LINKS.match(l))
    return re.sub(r"\n\s*\n(\s*\n)+", "\n\n", text)


def extract_html(path: Path) -> Extraction:
    return Extraction([html_to_text(path.read_text(encoding="utf-8", errors="replace"))])


def extract_md(path: Path) -> Extraction:
    return Extraction([path.read_text(encoding="utf-8")])


def extract(path: Path) -> Extraction:
    return {".pdf": extract_pdf, ".html": extract_html, ".md": extract_md}[path.suffix](path)
