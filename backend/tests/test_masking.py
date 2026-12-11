import pytest
from app.masking import mask

CASES = [
    ("NIK saya 3201234567890001 gimana?", "[NIK/NPWP DISAMARKAN]"),
    ("npwp 01.234.567.8-901.000", "[NIK/NPWP DISAMARKAN]"),
    ("6201234567890002", "[NIK/NPWP DISAMARKAN]"),
    ("email budi.s@gmail.com", "[EMAIL DISAMARKAN]"),
    ("wa 0812-3456-7890", "[NO HP DISAMARKAN]"),
    ("+62 812 3456 7890", "[NO HP DISAMARKAN]"),
]


@pytest.mark.parametrize("text,expected", CASES)
def test_masked(text, expected):
    out, flag = mask(text)
    assert expected in out and flag
    assert not any(ch.isdigit() for ch in out.replace("[NIK/NPWP DISAMARKAN]", "")) or "@" not in out


def test_6201_is_nik_not_hp():
    assert mask("6201234567890002")[0] == "[NIK/NPWP DISAMARKAN]"


@pytest.mark.parametrize("text", ["SPT tahun 2025 lampiran 1", "PTKP K/1 Rp 58.500.000"])
def test_unchanged(text):
    assert mask(text) == (text, False)
