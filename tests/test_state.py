import json
from pathlib import Path

import pytest

from vremake import schemas, state


def test_validate_rejects_bad_idea_id():
    bad = {"ideas": [{"id": "X1", "summary": "a", "source_quote": "b", "start": 0, "end": 1}]}
    with pytest.raises(schemas.SchemaError):
        schemas.validate(bad, "ideas")


def test_validate_accepts_good_ideas():
    good = {"ideas": [{"id": "I01", "summary": "a", "source_quote": "b", "start": 0, "end": 1}]}
    schemas.validate(good, "ideas")


def _touch(p: Path, text: str = "x") -> Path:
    p.write_text(text, encoding="utf-8")
    return p


def test_next_step_fresh_job(tmp_path):
    assert state.next_step(tmp_path) == "transcribe"


def test_mark_done_advances(tmp_path):
    v = _touch(tmp_path / "source.mp4")
    t = _touch(tmp_path / "transcript.json")
    state.mark_done(tmp_path, "transcribe", [v], [t])
    assert state.next_step(tmp_path) == "ideas"


def test_edit_script_invalidates_downstream(tmp_path):
    files = {n: _touch(tmp_path / n, n) for n in
             ["source.mp4", "transcript.json", "ideas.json", "script.vi.md",
              "fidelity.json", "timing.json", "shotlist.json", "final.mp4"]}
    f = files
    state.mark_done(tmp_path, "transcribe", [f["source.mp4"]], [f["transcript.json"]])
    state.mark_done(tmp_path, "ideas", [f["transcript.json"]], [f["ideas.json"]])
    state.mark_done(tmp_path, "rewrite", [f["ideas.json"]], [f["script.vi.md"]])
    state.mark_done(tmp_path, "fidelity", [f["script.vi.md"], f["ideas.json"]], [f["fidelity.json"]])
    state.mark_done(tmp_path, "narrate", [f["script.vi.md"]], [f["timing.json"]])
    state.mark_done(tmp_path, "shotlist", [f["timing.json"]], [f["shotlist.json"]])
    state.mark_done(tmp_path, "render", [f["shotlist.json"]], [f["final.mp4"]])
    assert state.next_step(tmp_path) is None
    f["script.vi.md"].write_text("đã sửa", encoding="utf-8")
    assert state.next_step(tmp_path) == "fidelity"
    data = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))
    schemas.validate(data, "state")
