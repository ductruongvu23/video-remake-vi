import json

import pytest

import vremake_cli as cli


def test_init_rejects_bad_aspect(tmp_path):
    v = tmp_path / "a.mp4"; v.write_bytes(b"x")
    with pytest.raises(SystemExit):
        cli.main(["init", str(v), "--aspect", "4:3", "--jobs-dir", str(tmp_path)])


def test_init_rejects_bad_tempo(tmp_path):
    v = tmp_path / "a.mp4"; v.write_bytes(b"x")
    assert cli.main(["init", str(v), "--tempo", "1.3", "--jobs-dir", str(tmp_path)]) == 2


def test_init_writes_job(tmp_path, capsys):
    v = tmp_path / "Video Toán có dấu.mp4"; v.write_bytes(b"x")
    assert cli.main(["init", str(v), "--aspect", "16:9", "--jobs-dir", str(tmp_path / "jobs")]) == 0
    job = tmp_path / "jobs" / "video-toan-co-dau"
    data = json.loads((job / "job.json").read_text(encoding="utf-8"))
    assert data["aspect"] == "16:9" and data["tempo"] == 1.12 and data["voice"] == "Hải Đăng"
    assert data["video"] == str(v.resolve())


def test_status_reports_next(tmp_path, capsys):
    v = tmp_path / "a.mp4"; v.write_bytes(b"x")
    cli.main(["init", str(v), "--jobs-dir", str(tmp_path), "--no-branding"])
    capsys.readouterr()
    assert cli.main(["status", "--job", str(tmp_path / "a")]) == 0
    out = capsys.readouterr().out
    assert "transcribe" in out and "skills/transcribe/SKILL.md" in out


def test_done_ideas_validates(tmp_path):
    job = tmp_path / "j"; job.mkdir()
    (job / "transcript.json").write_text("{}", encoding="utf-8")
    (job / "ideas.json").write_text(json.dumps({"ideas": [{"id": "bad"}]}), encoding="utf-8")
    assert cli.main(["done", "--job", str(job), "--step", "ideas"]) == 2


def test_done_rewrite_requires_tags(tmp_path):
    job = tmp_path / "j"; job.mkdir()
    (job / "ideas.json").write_text("{}", encoding="utf-8")
    (job / "script.vi.md").write_text("[I01] được\nthiếu mã\n", encoding="utf-8")
    assert cli.main(["done", "--job", str(job), "--step", "rewrite"]) == 2
