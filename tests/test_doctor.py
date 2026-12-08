import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("doctor", ROOT / "doctor.py")
doctor = importlib.util.module_from_spec(spec)
sys.modules["doctor"] = doctor
spec.loader.exec_module(doctor)


def _by_name(checks):
    return {c.name: c for c in checks}


def test_missing_shotcraft_reported(tmp_path):
    cfg = {"shotcraft_dir": str(tmp_path / "khong-co"), "venv": str(tmp_path)}
    c = _by_name(doctor.check_all(cfg, quick=True))["shotcraft"]
    assert c.ok is False
    assert "install" in c.fix


def test_quick_skips_models(tmp_path):
    names = set(_by_name(doctor.check_all({}, quick=True)))
    assert not {"whisper_model", "vieneu_model", "playwright"} & names
    assert {"python", "ffmpeg", "shotcraft", "verifier"} <= names


def test_find_codex_prefers_path(monkeypatch):
    monkeypatch.setattr(doctor.shutil, "which", lambda n: r"C:\bin\codex.exe" if n == "codex" else None)
    assert doctor.find_codex() == [r"C:\bin\codex.exe"]


def test_verifier_ok_with_env(monkeypatch):
    monkeypatch.setenv("VREMAKE_VERIFIER_CMD", "my-checker")
    c = _by_name(doctor.check_all({}, quick=True))["verifier"]
    assert c.ok is True
