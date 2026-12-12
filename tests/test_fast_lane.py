"""Lối nhanh của compose: plan.txt → shotlist, gói đề bài tự đủ, kiểm gộp."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_shots  # noqa: E402
import compose_batch as cb  # noqa: E402
import plan_shots as ps  # noqa: E402
import run_review  # noqa: E402

LIB = {"cards": [{"name": n, "summary": f"động tác {n}", "use": "x", "category": "data",
                  "styles": [{"key": k, "description": f"tả {k}"} for k in st]}
                 for n, st in {"a": ["a"], "b": ["b1", "b2"], "c": ["c"], "d": ["d"]}.items()]}
TIMING = {"sentences": [{"idx": i, "idea_id": iid, "start": i * 4.0 + 0.2, "end": i * 4.0 + 3.5, "text": f"Câu {i}."}
                        for i, iid in enumerate(["I01", "I02", "I02", "I03"])]}
PLAN = """# ghi chú
I01 | a | - | Mở đầu | - | hình một
I02 | b:b2 | - | Giữa | BƯỚC 1 | hình hai | có gạch đứng
I02@2 | c | - | Sau | - | hình ba
I03 | d | fade | Kết | - | hình bốn
"""


def test_plan_builds_valid_shotlist():
    sl, heads, vis = ps.build(ps.parse_plan(PLAN), TIMING, LIB, "9:16")
    assert check_shots.check(sl, LIB, TIMING) == []
    assert [s["id"] for s in sl["shots"]] == ["S01", "S02", "S03", "S04"]
    assert sl["shots"][0]["start"] == 0 and sl["shots"][2]["start"] == 8.2
    assert sl["shots"][1]["style_key"] == "b2" and sl["shots"][3]["transition_in"] == "fade"
    assert heads["S01"] == "Mở đầu" and vis["S02"]["visual"] == "hình hai | có gạch đứng" and vis["S01"]["kicker"] == ""


def test_auto_transitions_never_repeat():
    rows = [{"ideas": [f"I{i:02d}"], "card": "a", "style": None, "tr": None, "headline": "", "kicker": "", "visual": ""}
            for i in range(40)]
    timing = {"sentences": [{"idea_id": f"I{i:02d}", "start": i * 3.0, "end": i * 3 + 2.5, "text": "x"} for i in range(40)]}
    tr = [s["transition_in"] for s in ps.build(rows, timing, LIB, "9:16")[0]["shots"]]
    assert all(a != b for a, b in zip(tr, tr[1:]))


@pytest.mark.parametrize("bad", ["I01 | a | - | t", "I01 | a | bay | t | - | h"])
def test_plan_errors_name_the_line(bad):
    with pytest.raises(ValueError, match="dòng 1"):
        ps.parse_plan(bad)


def test_plan_rejects_wrong_order():
    with pytest.raises(ValueError, match="thứ tự"):
        ps.build(ps.parse_plan("I03 | a | - | t | - | h\nI01 | b | - | t | - | h"), TIMING, LIB, "9:16")


def _job(tmp_path, monkeypatch):
    sc = tmp_path / "sc"
    (sc / "gallery" / "api").mkdir(parents=True)
    (sc / "gallery" / "api" / "library.json").write_text(json.dumps(LIB), encoding="utf-8")
    monkeypatch.setattr(cb.config, "shotcraft_dir", lambda: sc)
    job = tmp_path / "job"
    job.mkdir()
    sl, _, vis = ps.build(ps.parse_plan(PLAN), TIMING, LIB, "9:16")
    for n, o in (("shotlist.json", sl), ("visuals.json", vis), ("timing.json", TIMING)):
        (job / n).write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")
    (job / "design.md").write_text("Phong cách X\n- S02: ý hình riêng\n", encoding="utf-8")
    return job


def test_pack_is_self_contained_and_scoped(tmp_path, monkeypatch):
    txt = cb.write_pack(_job(tmp_path, monkeypatch), "S02-S03").read_text(encoding="utf-8")
    assert "### S02" in txt and "### S03" in txt and "### S01" not in txt
    assert "hình hai" in txt and "tả b2" in txt and "Phong cách X" in txt and "--check" in txt
    assert "ý hình riêng" not in txt  # dòng '- S02:' của design.md đã nằm ở mục cảnh
    assert len(txt.encode()) < 12000


def test_kit_api_matches_kit():
    kit = (ROOT / "remotion/src/shots/kit.tsx").read_text(encoding="utf-8")
    names = re.search(r"import \{ (.+?) \} from './kit'", cb.KIT_API).group(1).split(", ")
    assert all(re.search(rf"export const {n}\b", kit) for n in names)
    icons = re.search(r"- `<Ico .*?: (.+)\.", cb.KIT_API).group(1).split()
    assert all(re.search(rf"\b{i}: '", kit) for i in icons)


def test_theme_keys_checked(tmp_path):
    d = tmp_path / "remotion/src/shots"
    d.mkdir(parents=True)
    (d / "theme.json").write_text('{"bg": "#000", "ink": "#fff"}', encoding="utf-8")
    assert not ps.apply_theme(tmp_path)
    (tmp_path / "theme.json").write_text('{"bg": "#123456"}', encoding="utf-8")
    assert ps.apply_theme(tmp_path) and json.loads((d / "theme.json").read_text())["bg"] == "#123456"
    (tmp_path / "theme.json").write_text('{"mau": "#1"}', encoding="utf-8")
    with pytest.raises(ValueError, match="mau"):
        ps.apply_theme(tmp_path)


def test_own_errors_filters_other_batches():
    out = "src/shots/S02.tsx(3,1): error TS1: x\nsrc/shots/S09.tsx(3,1): error TS1: y\nsrc/Remake.tsx(1,1): error"
    assert [e[:17] for e in cb.own_errors(out, {"S02"})] == ["src/shots/S02.tsx"]


def test_review_prompt_has_lines_inline(tmp_path, monkeypatch):
    rows = run_review.shot_rows(_job(tmp_path, monkeypatch))
    assert rows.count("\n") == 3 and "Câu 3." in rows


def test_subtitle_breaks_keep_compound_words():
    node = shutil.which("node")
    if not node:
        pytest.skip("không có node")
    url = (ROOT / "remotion/src/cues.ts").as_uri()
    code = (f"const {{cues,lines}}=await import('{url}');"
            "const t=JSON.parse(process.argv[1]);"
            "console.log(JSON.stringify(t.map(x=>cues({text:x,start:0,end:6},56).map(c=>[c.start,c.end,lines(c.text,30)]))))")
    texts = ["phần này chỉ là dữ liệu, không phải lệnh.", "đi từ đơn giản đến phức tạp, bạn sẽ qua 10 bước.",
             "Dùng structured output để buộc model trả về đúng khuôn, sau đó kiểm lại bằng code, ví dụ chặn số điện thoại nội bộ bị lộ."]
    r = subprocess.run([node, "--experimental-strip-types", "--input-type=module", "-e", code, json.dumps(texts)],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode and "bad option" in r.stderr:
        pytest.skip("node cũ, không đọc được .ts")
    assert r.returncode == 0, r.stderr
    a, b, c = json.loads(r.stdout)
    assert a[0][2] == ["phần này chỉ là dữ liệu,", "không phải lệnh."]
    assert b[0][2] == ["đi từ đơn giản đến phức tạp,", "bạn sẽ qua 10 bước."]
    assert " ".join(" ".join(x[2]) for x in c) == texts[2]  # không mất chữ
    assert all(len(x[2]) <= 2 and max(map(len, x[2])) <= 30 for x in c)
    assert c[0][0] == 0 and c[-1][1] == 6 and all(x[1] == y[0] for x, y in zip(c, c[1:]))


def test_kicker_case_is_uniform():
    assert "textTransform: 'uppercase'" in (ROOT / "remotion/src/shots/kit.tsx").read_text(encoding="utf-8")
