"""Các chỗ hổng tài liệu/công cụ phát hiện ở nghiệm thu A2: chọn kiểu thẻ, lint chữ sót, status chi tiết, bước rà soát."""
import json
import os
import time

import pytest

import check_shots as cs
import import_card as ic
import lint_cards as lc
import vremake_cli as cli

COMP = "import React from 'react';\nexport const {n}_DURATION = 120;\nexport const {n}: React.FC = () => null;\n"


def _multi(tmp_path):
    d = tmp_path / "type-assembly-moves"
    d.mkdir()
    for n in ("LetterformDriftAssembly", "SplitTextStagger", "TextOnPath"):
        (d / f"{n}.tsx").write_text(COMP.format(n=n), encoding="utf-8")
    return [p for p in d.iterdir()]


@pytest.mark.parametrize("style,want", [
    ("split-text-stagger", "SplitTextStagger"),
    ("drift-assembly", "LetterformDriftAssembly"),
    ("text-on-path", "TextOnPath"),
])
def test_style_picks_component_file(tmp_path, style, want):
    files = _multi(tmp_path)
    f, comp, dur = ic._main_component(files, style)
    assert f.stem == want and comp == want and dur == f"{want}_DURATION"


def test_unknown_style_stops_with_choices(tmp_path):
    files = _multi(tmp_path)
    with pytest.raises(SystemExit) as e:
        ic._main_component(files, "nope-style")
    assert "SplitTextStagger" in str(e.value)


def test_single_component_ignores_style(tmp_path):
    (tmp_path / "Big.tsx").write_text(COMP.format(n="Big"), encoding="utf-8")
    f, comp, _ = ic._main_component([tmp_path / "Big.tsx"], "whatever")
    assert comp == "Big"


def _job_with_wrapper(tmp_path, imported: str, style: str):
    job = tmp_path / "job"
    shots = job / "remotion" / "src" / "shots"
    cdir = shots / "cards" / "type-assembly-moves"
    cdir.mkdir(parents=True)
    for n in ("LetterformDriftAssembly", "SplitTextStagger", "TextOnPath"):
        (cdir / f"{n}.tsx").write_text(COMP.format(n=n), encoding="utf-8")
    (shots / "S20.tsx").write_text(
        f"import {{ {imported} }} from './cards/type-assembly-moves/{imported}';\n", encoding="utf-8")
    sl = {"aspect": "16:9", "fps": 60, "shots": [{"id": "S20", "idea_ids": ["I01"], "start": 0, "end": 3, "kind": "card",
                                                  "card": "type-assembly-moves", "style_key": style,
                                                  "transition_in": "cut", "clip": None}]}
    return job, sl


def test_check_shots_flags_style_component_mismatch(tmp_path):
    job, sl = _job_with_wrapper(tmp_path, "TextOnPath", "split-text-stagger")
    issues = cs.check_imported_styles(job, sl)
    assert [i.code for i in issues] == ["STYLE_COMPONENT_MISMATCH"] and "SplitTextStagger" in issues[0].detail


def test_check_shots_accepts_matching_style(tmp_path):
    job, sl = _job_with_wrapper(tmp_path, "TextOnPath", "text-on-path")
    assert cs.check_imported_styles(job, sl) == []


def _lint_job(tmp_path, card_src: str, script="[I01] Gemini 4 Neon đạt hạng A, giá 12 đô.\n"):
    job = tmp_path / "job"
    shots = job / "remotion" / "src" / "shots"
    (shots / "cards" / "demo").mkdir(parents=True)
    (shots / "cards" / "demo" / "Demo.tsx").write_text(card_src, encoding="utf-8")
    (shots / "cards" / "demo" / "Unused.tsx").write_text("const T = 'Launch film dashboard';\n", encoding="utf-8")
    (shots / "S01.tsx").write_text("import { Demo } from './cards/demo/Demo';\n", encoding="utf-8")
    (job / "script.vi.md").write_text(script, encoding="utf-8")
    return job


def test_lint_catches_leftovers(tmp_path):
    src = """import React from 'react';
const NAV = ['Home', 'Inbox', 'Settings'];
const KPI = 'Q2 · $11M';
const OK = 'Gemini 4 Neon hạng A';
const DUP = 'Phân Phân tích';
const ZH = '让你的 agent';
// const COMMENTED = 'Hello world';
const style = { fontFamily: 'Inter, sans-serif', color: '#fff', transform: 'translateX(20px)' };
const P = 'M16 16h96v26H42Z';
export const Demo: React.FC = () => <div style={style}>Every shot, tuned <b>{a && b}</b><ShotcraftMark /></div>;
"""
    issues = lc.lint(_lint_job(tmp_path, src))
    codes = {(i["code"], i["line"]) for i in issues}
    assert ("CHU_LA", 2) in codes                       # mảng nav tiếng Anh
    assert ("SO_LIEU", 3) in codes                      # $11M không có trong kịch bản
    assert not any(i["line"] == 4 for i in issues)      # tên riêng + tiếng Việt có trong kịch bản
    assert ("LAP_CHU", 5) in codes
    assert ("CHU_LA", 6) in codes                       # chữ Trung
    assert not any(i["line"] in (7, 8, 9) for i in issues)  # chú thích, CSS, đường SVG
    assert ("CHU_LA", 10) in codes and ("THUONG_HIEU", 10) in codes
    assert not any("Unused" in i["file"] for i in issues)   # file kiểu không được import thì bỏ qua


def test_lint_allow_and_lint_ok(tmp_path):
    src = "const A = 'Godot Engine';\nconst B = 'internal key'; // lint-ok: khoá nội bộ\nconst C = 'Bước 2 của 3';\n"
    job = _lint_job(tmp_path, src)
    assert [i["line"] for i in lc.lint(job)] == [1]
    (job / "lint_allow.txt").write_text("Godot  # tên engine\nEngine\n", encoding="utf-8")
    assert lc.lint(job) == []


def test_lint_no_false_positives(tmp_path):
    src = """const a = { color: BRAND.ink, fontFamily: BRAND.font };
const b = 'AI phụ chạy song song';
const c = 'FFFFFF';
const d = BRAND.name;
const e = 'Hạng A Hạng A';
"""
    issues = lc.lint(_lint_job(tmp_path, src, script="[I01] AI phụ chạy song song, hạng A.\n"))
    assert {(i["code"], i["line"]) for i in issues} == {("THUONG_HIEU", 4), ("LAP_CHU", 5)}


def test_status_shotlist_shows_progress(tmp_path, capsys):
    job = _lint_job(tmp_path, "const A = 'Hello there';\n")
    (job / "remotion" / "package.json").write_text("{}", encoding="utf-8")
    (job / "design.md").write_text("x", encoding="utf-8")
    rows = cli.compose_progress(job)
    text = "\n".join(rows)
    assert "[x] 1. design.md" in text and "[ ] 2. shotlist.json chưa có" in text
    assert "[ ] 6. ảnh tĩnh" in text


def test_status_requires_review_before_done(tmp_path, monkeypatch, capsys):
    job = tmp_path / "job"; job.mkdir()
    (job / "final.mp4").write_bytes(b"x")
    monkeypatch.setattr(cli.state, "next_step", lambda j: None)
    assert cli.main(["status", "--job", str(job)]) == 0
    out = capsys.readouterr().out
    assert "BƯỚC TIẾP: review" in out and "XONG" not in out
    (job / "review.json").write_text(json.dumps({"issues": [{"shot": "S02", "severity": "nang", "note": "lộ logo"}]}),
                                     encoding="utf-8")
    cli.main(["status", "--job", str(job)])
    assert "lỗi nặng" in capsys.readouterr().out
    (job / "review.json").write_text(json.dumps({"issues": [], "reviewer": "subagent"}), encoding="utf-8")
    cli.main(["status", "--job", str(job)])
    assert "XONG" in capsys.readouterr().out
    old = time.time() - 100
    os.utime(job / "review.json", (old, old))     # render lại sau lần rà → phải rà lại
    cli.main(["status", "--job", str(job)])
    assert "BƯỚC TIẾP: review" in capsys.readouterr().out
