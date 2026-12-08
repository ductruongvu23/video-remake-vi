import pytest

from vremake import normalize_vi as nv
from vremake.config import PACKAGE_DIR

LEX = nv.load_lexicon(PACKAGE_DIR / "dict" / "pronunciation.vi.tsv")


@pytest.mark.parametrize("src,want", [
    ("3,5", "ba phẩy năm"),
    ("2024", "hai nghìn không trăm hai mươi tư"),
    ("15", "mười lăm"),
    ("21", "hai mươi mốt"),
    ("105", "một trăm linh năm"),
    ("50%", "năm mươi phần trăm"),
    ("x^2", "x mũ hai"),
    ("√3", "căn ba"),
    ("1/2", "một phần hai"),
    ("π", "pi"),
    ("v2.1", "phiên bản hai chấm một"),
    ("SHIFT", "Síp"),
    ("CALC", "Can"),
    ("SOLVE", "Xôn"),
    ("Claude", "Clốt"),
])
def test_normalize_exact(src, want):
    assert nv.normalize(src, LEX) == want


@pytest.mark.parametrize("n,want", [
    ("0", "không"), ("10", "mười"), ("14", "mười bốn"), ("25", "hai mươi lăm"),
    ("1000", "một nghìn"), ("1005", "một nghìn không trăm linh năm"),
    ("1000000", "một triệu"), ("-5", "âm năm"),
])
def test_number_to_words(n, want):
    assert nv.number_to_words(n) == want


def test_sentence_mixed():
    out = nv.normalize("Bấm SHIFT rồi nhập x^2 - 5x + 6 = 0.", LEX)
    assert out == "Bấm Síp rồi nhập x mũ hai trừ năm x cộng sáu bằng không."


def test_lexicon_whole_word_only():
    assert nv.normalize("CALCULATOR", LEX) == "CALCULATOR"
