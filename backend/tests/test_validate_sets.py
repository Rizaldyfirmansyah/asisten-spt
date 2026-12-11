from eval.validate_sets import check_golden, check_kalibrasi


def _g(i, kat="K1", **kw):
    r = dict(id=f"Q{i:02d}", kategori=kat, pertanyaan=f"pertanyaan unik nomor {i} abc{i}", jawaban_acuan="a",
             sumber_id="D01", kutipan_bukti="kutipan", dalam_cakupan="1")
    if kat == "K7":
        r.update(jawaban_acuan="", sumber_id="", kutipan_bukti="", dalam_cakupan="0")
    return r | kw


def _golden():
    return [_g(i) for i in range(1, 56)] + [_g(i, "K7") for i in range(56, 61)]


def test_golden_valid():
    assert check_golden(_golden(), {"D01"}) == []


def test_golden_errors():
    rows = _golden()
    rows[0]["sumber_id"] = "D99"
    rows[1]["kutipan_bukti"] = "x" * 201
    rows[57]["sumber_id"] = "D01"
    errs = " ".join(check_golden(rows, {"D01"}))
    assert "D99" in errs and "201" in errs and "K7" in errs


def test_kalibrasi_rules():
    kal = [dict(id=f"C{i:02d}", pertanyaan=f"soal kalibrasi lain {i} zz{i}", dalam_cakupan="1" if i <= 15 else "0")
           for i in range(1, 31)]
    assert check_kalibrasi(kal, _golden()) == []
    kal[0]["pertanyaan"] = _golden()[0]["pertanyaan"]
    assert any("mirip Q01" in e for e in check_kalibrasi(kal, _golden()))
