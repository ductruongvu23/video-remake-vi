"""Chuyển cảnh không được nháy màu nền: cảnh cũ phải nằm dưới cảnh mới, và khoá đoạn phải tính cả cảnh cũ."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_previous_shot_is_held_and_keyed():
    remake = (ROOT / "remotion" / "src" / "Remake.tsx").read_text(encoding="utf-8")
    render = (ROOT / "scripts" / "render.mjs").read_text(encoding="utf-8")
    assert "+ hold" in remake and "? TRANSITION_FRAMES : 0" in remake
    assert "under: under ? shotKey(under) : null" in render
