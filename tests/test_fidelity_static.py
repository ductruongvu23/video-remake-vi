import check_fidelity_static as cfs


def _tr(*texts):
    return {"language": "vi", "duration": 10.0,
            "segments": [{"id": i, "start": i, "end": i + 1, "text": t, "avg_logprob": -0.1, "flags": []}
                         for i, t in enumerate(texts)]}


def _ideas(*ids):
    return {"ideas": [{"id": i, "summary": "s", "source_quote": "q", "start": 0, "end": 1} for i in ids]}


def _codes(issues):
    return [(i.code, i.idea_id) for i in issues]


def test_parse_script():
    s = cfs.parse_script("# Tiêu đề\n\n[I01] Câu một.\n[I02] Câu hai.\n")
    assert [(x.idea_id, x.text) for x in s] == [("I01", "Câu một."), ("I02", "Câu hai.")]


def test_missing_idea():
    issues = cfs.check(_tr("a"), _ideas("I01", "I02", "I03"), "[I01] a\n[I03] c\n", [])
    assert ("MISSING_IDEA", "I02") in _codes(issues)


def test_order():
    issues = cfs.check(_tr("a"), _ideas("I01", "I02", "I03"), "[I01] a\n[I03] c\n[I02] b\n", [])
    assert "ORDER" in [c for c, _ in _codes(issues)]


def test_untagged_line():
    issues = cfs.check(_tr("a"), _ideas("I01"), "[I01] a\nkhông có mã\n", [])
    assert "UNTAGGED" in [c for c, _ in _codes(issues)]


def test_unknown_id():
    issues = cfs.check(_tr("a"), _ideas("I01"), "[I01] a\n[I09] b\n", [])
    assert ("UNKNOWN_ID", "I09") in _codes(issues)


def test_missing_number():
    issues = cfs.check(_tr("Ta có x = 3,5 nhé"), _ideas("I01"), "[I01] Ta có x bằng ba.\n", [])
    assert "MISSING_NUMBER" in [c for c, _ in _codes(issues)]


def test_number_kept_passes():
    assert cfs.check(_tr("Ta có x = 3,5 nhé"), _ideas("I01"), "[I01] Vậy x = 3,5.\n", []) == []


def test_number_words_not_required():
    # Review Focus 2: transcript ghi bằng chữ, kịch bản ghi số → không lỗi.
    assert cfs.check(_tr("ba mươi học sinh"), _ideas("I01"), "[I01] Có 30 học sinh.\n", []) == []


def test_thousands_and_decimal_normalized():
    assert cfs.numbers("1.000 và 2,5 và 2.5") == {"1000", "2.5"}


def test_math_tokens():
    assert {"2^3", "√2"} <= cfs.numbers("tính 2^3 cộng √2")


def test_missing_name():
    issues = cfs.check(_tr("Dùng máy Casio fx-580VN X"), _ideas("I01"), "[I01] Dùng máy tính.\n",
                       ["Casio fx-580VN X"])
    assert ("MISSING_NAME", None) in _codes(issues)
