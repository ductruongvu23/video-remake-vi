import json

import card_index
from conftest import FIXTURES

LIB = json.loads((FIXTURES / "library.min.json").read_text(encoding="utf-8"))


def test_card_index_excludes_used():
    shotlist = {"shots": [
        {"kind": "card", "card": "card-a"}, {"kind": "card", "card": "card-c"}, {"kind": "playwright", "card": None}]}
    rows = card_index.rows(LIB, used=card_index.used_cards(shotlist))
    assert [r["name"] for r in rows] == ["card-b", "card-d", "card-e"]


def test_card_index_filter_category():
    rows = card_index.rows(LIB, used=set(), category="data")
    assert [r["name"] for r in rows] == ["card-a"]


def test_render_table_has_styles():
    out = card_index.render(card_index.rows(LIB, used=set()))
    assert "card-b-alt" in out and out.count("\n") >= 6
