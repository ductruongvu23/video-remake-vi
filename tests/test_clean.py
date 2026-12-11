import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import vremake_cli  # noqa: E402


def _job(tmp_path: Path) -> Path:
    job = tmp_path / "my-job"
    (job / "segments").mkdir(parents=True)
    (job / "segments" / "S01.mp4").write_bytes(b"x" * 1000)
    (job / "stills").mkdir()
    (job / "stills" / "a.png").write_bytes(b"x" * 500)
    (job / "review").mkdir()
    (job / "review" / "S01.jpg").write_bytes(b"x" * 200)
    (job / "render.log").write_text("log")
    (job / "final.mp4").write_bytes(b"v" * 300)
    (job / "source.mp4").write_bytes(b"s" * 100)
    for keep in ("job.json", "script.vi.md", "narration.wav", "shotlist.json", "review.json"):
        (job / keep).write_text(json.dumps({}))
    return job


def test_clean_keeps_editable_files(tmp_path):
    job = _job(tmp_path)
    freed, _ = vremake_cli.clean_job(job)
    assert freed >= 1700
    for gone in ("segments", "stills", "review", "render.log"):
        assert not (job / gone).exists()
    for keep in ("final.mp4", "source.mp4", "script.vi.md", "narration.wav", "shotlist.json", "review.json"):
        assert (job / keep).exists()


def test_clean_deliver_and_deep(tmp_path):
    job = _job(tmp_path)
    out = tmp_path / "giao"
    vremake_cli.clean_job(job, deliver=out, deep=True)
    assert (out / "my-job.mp4").read_bytes() == b"v" * 300
    assert not (job / "final.mp4").exists() and not (job / "source.mp4").exists()
    assert (job / "delivered.json").exists()


def test_dry_run_deletes_nothing(tmp_path):
    job = _job(tmp_path)
    freed, _ = vremake_cli.clean_job(job, dry=True)
    assert freed > 0 and (job / "segments" / "S01.mp4").exists()
