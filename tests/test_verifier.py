import json

import pytest

import run_verifier as rv

GOOD = {"verdict": "PASS", "missing_from_ideas": [], "items": [
    {"idea_id": "I01", "status": "khop", "source_quote": "a", "script_quote": "b", "note": ""}],
    "extra_content": [], "verifier": "x", "round": 1}


def test_resolve_order():
    cfg = {"codex_cmd": ["codex"], "claude_cmd": ["claude"]}
    assert rv.resolve_verifier({"VREMAKE_VERIFIER_CMD": "my -x"}, cfg, True).kind == "env"
    assert rv.resolve_verifier({}, cfg, True).kind == "subagent"
    v = rv.resolve_verifier({}, cfg, False)
    assert v.kind == "codex" and v.cmd[0] == "codex"
    assert rv.resolve_verifier({}, {"claude_cmd": ["claude"]}, False).kind == "claude"
    assert rv.resolve_verifier({}, {}, False).kind == "none"


def test_extract_json_fenced_and_chatty():
    raw = "Đây là kết quả:\n```json\n" + json.dumps(GOOD) + "\n```\nXong."
    assert rv.extract_json(raw)["verdict"] == "PASS"
    raw2 = "blah " + json.dumps(GOOD) + " hết"
    assert rv.extract_json(raw2)["items"][0]["idea_id"] == "I01"


def test_extract_json_garbage_raises():
    import pytest
    with pytest.raises(ValueError):
        rv.extract_json("không có json")


def test_bad_output_twice_returns_fail(tmp_path):
    calls = []

    def runner(prompt):
        calls.append(prompt)
        return "rác rác"

    f = rv.verify_with(runner, "prompt", "codex", 2)
    assert f["verdict"] == "FAIL"
    assert "invalid verifier output" in f["items"][0]["note"] if f["items"] else "invalid verifier output" in f["extra_content"][0]
    assert len(calls) == 2


def test_is_pass_rules():
    assert rv.is_pass(GOOD)
    bad = json.loads(json.dumps(GOOD)); bad["items"][0]["status"] = "thieu"
    assert not rv.is_pass(bad)
    bad2 = json.loads(json.dumps(GOOD)); bad2["missing_from_ideas"] = ["ý x"]
    assert not rv.is_pass(bad2)
    bad3 = json.loads(json.dumps(GOOD)); bad3["extra_content"] = ["thêm"]
    assert not rv.is_pass(bad3)


def test_verdict_recomputed_from_items():
    # Phiên chấm ghi PASS nhưng có ý thiếu → vẫn phải FAIL.
    lie = json.loads(json.dumps(GOOD)); lie["items"][0]["status"] = "sai_nghia"
    f = rv.verify_with(lambda p: json.dumps(lie), "p", "codex", 1)
    assert f["verdict"] == "FAIL"


def test_runner_crash_is_infra_not_fail():
    import run_verifier as rv

    def boom(_p):
        raise RuntimeError("TLS UnknownIssuer")
    with pytest.raises(rv.InfraError):
        rv.verify_with(boom, "p", "codex", 1)


def _job(tmp_path):
    import shutil
    from pathlib import Path
    src = Path(__file__).parent / "fixtures" / "fid" / "good"
    job = tmp_path / "job"
    shutil.copytree(src, job)
    return job


def test_corrections_in_prompt_and_validated(tmp_path):
    job = _job(tmp_path)
    (job / "asr_corrections.json").write_text(json.dumps({"corrections": [
        {"segment_id": 0, "heard": "Kadot", "correct": "Godot", "evidence": "khung 13 s"}]}), encoding="utf-8")
    assert "## asr_corrections.json" in rv.build_prompt(job) and "Godot" in rv.build_prompt(job)
    (job / "asr_corrections.json").write_text(json.dumps({"corrections": [{"heard": "a", "correct": "b"}]}),
                                              encoding="utf-8")
    with pytest.raises(ValueError):
        rv.build_prompt(job)


def test_tampered_transcript_detected(tmp_path):
    from vremake import state
    job = _job(tmp_path)
    tr = job / "transcript.json"
    state.mark_done(job, "transcribe", [tr], [tr])
    assert not rv.transcript_tampered(job)
    tr.write_text(tr.read_text(encoding="utf-8").replace("}", " }", 1), encoding="utf-8")
    assert rv.transcript_tampered(job)
