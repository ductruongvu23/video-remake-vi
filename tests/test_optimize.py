import json

from PIL import Image

import compose_batch
import run_review
from contact_sheet import make_sheets
from lint_cards import parse_shots


def _img(p, w=108, h=192):
    Image.new("RGB", (w, h), (30, 40, 50)).save(p)
    return p


def test_contact_sheet_six_per_sheet(tmp_path):
    items = [(_img(tmp_path / f"S{i:02d}.jpg"), f"S{i:02d}") for i in range(1, 8)]
    outs = make_sheets(items, tmp_path / "sheets" / "sheet", "9:16")
    assert [o.name for o in outs] == ["sheet-1.jpg", "sheet-2.jpg"]
    with Image.open(outs[0]) as im:
        assert im.width > im.height * 0.7  # 3 cột × 2 hàng


def test_contact_sheet_skips_missing(tmp_path):
    assert make_sheets([(tmp_path / "khong-co.jpg", "S01")], tmp_path / "s", "16:9") == []


def test_parse_shots():
    assert parse_shots("S01-S03,S07") == {"S01", "S02", "S03", "S07"}
    assert parse_shots("S9-S10") == {"S9", "S10"}


def _job(tmp_path, n=10):
    job = tmp_path / "job"
    (job / "review").mkdir(parents=True)
    shots = [{"id": f"S{i:02d}", "idea_ids": [f"I{i:02d}"], "start": i - 1.0, "end": float(i), "kind": "card",
              "card": f"the-{i}", "style_key": None, "transition_in": "fade" if i % 2 else "cut", "clip": None}
             for i in range(1, n + 1)]
    (job / "shotlist.json").write_text(json.dumps({"aspect": "9:16", "fps": 60, "shots": shots}), encoding="utf-8")
    sents = [{"idx": i, "idea_id": f"I{i + 1:02d}", "text": f"câu số {i + 1}", "start": i + 0.1, "end": i + 0.9}
             for i in range(n)]
    (job / "timing.json").write_text(json.dumps({"sentences": sents}, ensure_ascii=False), encoding="utf-8")
    for s in shots:
        _img(job / "review" / f"{s['id']}.jpg")
    return job


def test_split_batches(tmp_path):
    job = _job(tmp_path, 10)
    assert compose_batch.split(job, 4) == ["S01-S04", "S05-S08", "S09-S10"]


def test_batch_prompt_lists_only_batch(tmp_path):
    job = _job(tmp_path, 10)
    p = compose_batch.build_prompt(job, {"S02", "S03"})
    assert "**S02**" in p and "**S03**" in p and "**S04**" not in p
    assert "câu số 2" in p and "--shots S02,S03" in p


def _manifest(job, keys):
    (job / "segments").mkdir(exist_ok=True)
    (job / "segments" / "manifest.json").write_text(
        json.dumps({"segments": {k: {"key": v} for k, v in keys.items()}}), encoding="utf-8")


def test_incremental_review_flow(tmp_path, capsys):
    job = _job(tmp_path, 4)
    keys = {f"S0{i}": f"k{i}" for i in range(1, 5)}
    _manifest(job, keys)
    assert run_review.changed_since_review(job) == (None, None)  # chưa rà → rà toàn bộ
    first = {"issues": [{"shot": "S02", "severity": "nang", "note": "chữ Anh"},
                        {"shot": "S04", "severity": "nhe", "note": "hơi trống"}], "summary": "v1"}
    assert run_review.write(job, first, "subagent") == 1
    rv = json.loads((job / "review.json").read_text(encoding="utf-8"))
    assert rv["segment_keys"] == keys and rv["round"] == 1 and rv["reviewed"] == "all"

    _manifest(job, {**keys, "S02": "k2-moi"})  # chỉ S02 được sửa và render lại
    changed, prev = run_review.changed_since_review(job)
    assert changed == {"S02"}
    prompt = run_review.build_prompt_incremental(job, changed, prev, attached=False)
    assert "S02.jpg" in prompt and "S03.jpg" not in prompt and "chữ Anh" in prompt
    assert run_review.write(job, {"issues": [], "summary": "đã sửa"}, "subagent", changed, prev) == 0
    rv = json.loads((job / "review.json").read_text(encoding="utf-8"))
    assert [i["shot"] for i in rv["issues"]] == ["S04"]  # lỗi nhẹ của cảnh không đổi được giữ
    assert rv["round"] == 2 and rv["reviewed"] == ["S02"]


def test_full_flag_forces_full_review(tmp_path):
    job = _job(tmp_path, 2)
    _manifest(job, {"S01": "a", "S02": "b"})
    run_review.write(job, {"issues": [], "summary": ""}, "subagent")
    _manifest(job, {"S01": "a2", "S02": "b"})
    assert run_review.plan(job, full=False)[0] == {"S01"}
    assert run_review.plan(job, full=True)[0] is None
