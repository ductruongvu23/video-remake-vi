import copy
import json

import check_shots as cs
from conftest import FIXTURES

LIB = json.loads((FIXTURES / "library.min.json").read_text(encoding="utf-8"))
TIMING = {"tempo": 1.12, "voice": "x", "sample_rate": 48000, "sentences": [
    {"idx": 0, "idea_id": "I01", "text": "a", "start": 0.0, "end": 2.0},
    {"idx": 1, "idea_id": "I02", "text": "b", "start": 2.5, "end": 5.0},
    {"idx": 2, "idea_id": "I03", "text": "c", "start": 5.5, "end": 8.0}]}


def _shot(i, ideas, start, end, card="card-a", tr="cut", kind="card", clip=None):
    return {"id": f"s{i}", "idea_ids": ideas, "start": start, "end": end, "kind": kind,
            "card": card if kind == "card" else None, "style_key": card if kind == "card" else None,
            "transition_in": tr, "clip": clip}


def _valid():
    return {"aspect": "9:16", "fps": 60, "shots": [
        _shot(1, ["I01"], 0.0, 2.5, "card-a", "cut"),
        _shot(2, ["I02"], 2.5, 5.5, "card-b", "whip"),
        _shot(3, ["I03"], 5.5, 9.0, None, "fade", kind="playwright", clip="clips/demo.mp4")]}


def _codes(issues):
    return [i.code for i in issues]


def test_valid_shotlist_passes():
    assert cs.check(_valid(), LIB, TIMING) == []


def test_dup_card():
    s = _valid(); s["shots"][1]["card"] = "card-a"; s["shots"][1]["style_key"] = "card-a"
    assert "DUP_CARD" in _codes(cs.check(s, LIB, TIMING))


def test_same_transition_adjacent():
    s = _valid(); s["shots"][1]["transition_in"] = "cut"
    assert "SAME_TRANSITION_ADJACENT" in _codes(cs.check(s, LIB, TIMING))


def test_unknown_card_and_style():
    s = _valid(); s["shots"][0]["card"] = "khong-co"
    assert "UNKNOWN_CARD" in _codes(cs.check(s, LIB, TIMING))
    s = _valid(); s["shots"][1]["style_key"] = "card-b-zzz"
    assert "UNKNOWN_STYLE" in _codes(cs.check(s, LIB, TIMING))


def test_idea_uncovered():
    s = _valid(); s["shots"][2]["idea_ids"] = ["I02"]
    assert "IDEA_UNCOVERED" in _codes(cs.check(s, LIB, TIMING))


def test_gap_or_overlap():
    s = _valid(); s["shots"][1]["start"] = 2.7
    assert "GAP_OR_OVERLAP" in _codes(cs.check(s, LIB, TIMING))
    s = _valid(); s["shots"][0]["start"] = 0.5
    assert "GAP_OR_OVERLAP" in _codes(cs.check(s, LIB, TIMING))
    s = _valid(); s["shots"][2]["end"] = 7.0
    assert "GAP_OR_OVERLAP" in _codes(cs.check(s, LIB, TIMING))


def test_playwright_no_clip():
    s = _valid(); s["shots"][2]["clip"] = None
    assert "PLAYWRIGHT_NO_CLIP" in _codes(cs.check(s, LIB, TIMING))


def test_remaining_cards():
    assert cs.remaining_cards(_valid(), LIB) == 3
