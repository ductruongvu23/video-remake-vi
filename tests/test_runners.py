import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import compose_batch  # noqa: E402
import run_review  # noqa: E402


def test_runner_auto_order(tmp_path):
    cfg = {"codex_cmd": ["codex"], "claude_cmd": ["claude"]}
    kinds = [k for k, _ in compose_batch.runner_cmds(cfg, tmp_path, "auto")]
    assert kinds == ["codex", "claude"]
    codex = compose_batch.runner_cmds(cfg, tmp_path, "codex")[0][1]
    assert "sandbox_workspace_write.network_access=true" in codex


def test_runner_claude_only_and_model(tmp_path, monkeypatch):
    monkeypatch.setenv("VREMAKE_BATCH_MODEL", "haiku")
    cmds = compose_batch.runner_cmds({"codex_cmd": ["codex"], "claude_cmd": ["claude"]}, tmp_path, "claude")
    assert [k for k, _ in cmds] == ["claude"]
    cmd = cmds[0][1]
    assert cmd[:2] == ["claude", "-p"] and "haiku" in cmd and "acceptEdits" in cmd
    assert "bypassPermissions" not in cmd


def test_runner_none():
    assert compose_batch.runner_cmds({}, Path("."), "auto") == []


def test_quota_detect():
    assert compose_batch.quota_hit("ERROR: You've hit your usage limit.")
    assert not compose_batch.quota_hit("S01: xong")


def test_claude_review_cmd_read_only():
    cmd = run_review.claude_review_cmd(["claude"])
    assert "-p" in cmd and "Read,Glob" in cmd and "Edit" not in " ".join(cmd)


def test_review_falls_back_to_claude(tmp_path, monkeypatch):
    import subprocess
    from types import SimpleNamespace
    from run_verifier import Verifier
    calls = []
    monkeypatch.setattr(run_review, "images", lambda job, names=None: [tmp_path / "S01.jpg"])
    monkeypatch.setattr(run_review, "plan", lambda job, full: (None, None))
    monkeypatch.setattr(run_review, "resolve_verifier", lambda *a: Verifier("codex", ["codex", "exec", "-"]))
    monkeypatch.setattr(run_review.config, "load", lambda: {"claude_cmd": ["claude"]})
    monkeypatch.setattr(run_review, "review_images", lambda job, ch: [])
    monkeypatch.setattr(run_review, "build_prompt", lambda job, attached: "p")
    monkeypatch.setattr(run_review, "extract", lambda raw: {"issues": [], "summary": raw})
    got = {}
    monkeypatch.setattr(run_review, "write", lambda job, obj, kind, *a: got.setdefault("kind", kind) and 0)

    def fake_run(cmd, **kw):
        calls.append(cmd[0])
        out = b"" if cmd[0] == "codex" else b'{"issues": []}'
        return SimpleNamespace(stdout=out, stderr=b"usage limit", returncode=1 if not out else 0)
    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(sys, "argv", ["run_review.py", "--job", str(tmp_path)])
    run_review.main()
    assert calls == ["codex", "claude"] and got["kind"] == "claude"
