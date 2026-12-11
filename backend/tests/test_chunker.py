from indexing.chunker import chunk_text, normalize
from indexing.extract import Extraction, is_broken, strip_boilerplate


def test_normalize():
    assert normalize("a  b\r\n\n\n\n\nc") == "a b\n\nc"


def test_size_and_overlap():
    text = "\n\n".join(f"Paragraf nomor {i} berisi kalimat tentang pelaporan SPT di Coretax." for i in range(40))
    chunks = chunk_text(text, 500)
    assert len(chunks) > 1
    overlap = round(0.15 * 500)
    assert all(len(c) <= 500 + overlap + 1 for c in chunks)
    # chunk i>1 starts with the tail of chunk i-1 (the overlap)
    tail = chunks[0].split()[-3:]
    assert " ".join(tail) in chunks[1][:overlap + 5]


def test_long_paragraph_split_by_sentence_then_word():
    chunks = chunk_text("Kalimat satu. " * 100 + "x" * 900, 500)
    assert all(len(c) <= 500 + 75 + 1 for c in chunks)


def test_numbered_step_stays_with_next_line():
    par = "\n".join(["Intro " * 30, "1. Klik menu Surat Pemberitahuan", "pilih Konsep SPT", "Penutup " * 30])
    chunks = chunk_text(par, 200)
    joined = [c for c in chunks if "1. Klik menu" in c][0]
    assert "pilih Konsep SPT" in joined


def test_broken_page_detection():
    assert is_broken("กขฃค abc")  # mostly non-latin
    assert not is_broken("Pelaporan SPT Tahunan 2025, Rp 58.500.000.")


def test_strip_boilerplate():
    pages = [f"Header DJP\nisi halaman {i}\n{i}\nwww.pajak.go.id" for i in range(4)]
    out = strip_boilerplate(pages)
    assert all(p == f"isi halaman {i}" for i, p in enumerate(out))
    assert Extraction(["a", "b"], [2]).text == "a"


def test_html_inline_tags_do_not_split_words():
    from indexing.extract import html_to_text

    html = ("<body><main><p>Lompat ke isi utama</p><p>Per 1 Januari, <span>D</span>irektorat <b>J</b>enderal Pajak "
            "melakukan <a href='#'>perubahan</a> proses.</p><p>Paragraf kedua.</p></main></body>")
    out = html_to_text(html)
    assert "Direktorat Jenderal Pajak melakukan perubahan proses." in out
    assert "Lompat ke isi utama" not in out and "Paragraf kedua." in out
