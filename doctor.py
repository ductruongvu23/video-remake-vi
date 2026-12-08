"""Kiểm tra môi trường video-remake-vi.

    python doctor.py [--quick] [--json]

Thoát 0 khi mọi mục bắt buộc đều đạt.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
from vremake import config as vconfig  # noqa: E402

INSTALL = "powershell -ExecutionPolicy Bypass -File install.ps1" if os.name == "nt" else "bash install.sh"


@dataclass
class Check:
    name: str
    ok: bool
    detail: str
    fix: str
    required: bool = True


def find_codex() -> list[str] | None:
    p = shutil.which("codex")
    if p:
        return [p]
    if os.name == "nt":
        try:
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-AppxPackage -Name 'OpenAI.Codex').InstallLocation"],
                capture_output=True, text=True, timeout=30).stdout.strip()
        except Exception:
            out = ""
        if out:
            exe = Path(out) / "app" / "resources" / "codex.exe"
            if exe.exists():
                return [str(exe)]
    return None


def find_claude() -> list[str] | None:
    p = shutil.which("claude")
    return [p] if p else None


def _has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def _run_ok(cmd: list[str]) -> tuple[bool, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, shell=(os.name == "nt"))
        return r.returncode == 0, (r.stdout or r.stderr).strip().splitlines()[0] if (r.stdout or r.stderr) else ""
    except Exception as e:  # noqa: BLE001
        return False, str(e)


def check_all(cfg: dict, quick: bool = False) -> list[Check]:
    checks: list[Check] = []
    v = sys.version_info
    checks.append(Check("python", (v.major, v.minor) == (3, 12), sys.version.split()[0],
                        f"Chạy doctor bằng venv đã cài: {vconfig.home() / 'venv'}. Hoặc {INSTALL}"))

    missing = [m for m in ("faster_whisper", "vieneu", "jsonschema", "imageio_ffmpeg", "pyloudnorm", "soundfile")
               if not _has_module(m)]
    checks.append(Check("venv_packages", not missing, "thiếu: " + ", ".join(missing) if missing else "đủ",
                        INSTALL))

    try:
        ff = vconfig.ffmpeg() if _has_module("imageio_ffmpeg") or cfg.get("ffmpeg") else None
    except Exception:  # noqa: BLE001
        ff = None
    checks.append(Check("ffmpeg", bool(ff and Path(ff).exists()), ff or "không có", INSTALL))

    if not quick:
        ok = False
        if _has_module("faster_whisper"):
            try:
                from huggingface_hub import scan_cache_dir
                model = cfg.get("whisper_model", "large-v3-turbo")
                ok = any(model in r.repo_id for r in scan_cache_dir().repos)
            except Exception:  # noqa: BLE001
                ok = False
        checks.append(Check("whisper_model", ok, cfg.get("whisper_model", "large-v3-turbo"), INSTALL))
        vok = False
        if _has_module("vieneu"):
            try:
                from huggingface_hub import scan_cache_dir
                vok = any("vieneu" in r.repo_id.lower() for r in scan_cache_dir().repos)
            except Exception:  # noqa: BLE001
                vok = False
        checks.append(Check("vieneu_model", vok, "VieNeu-TTS V3 Turbo", INSTALL))

    node = shutil.which("node")
    nok, ndetail = (_run_ok(["node", "--version"]) if node else (False, "không có node"))
    if nok:
        try:
            nok = int(ndetail.lstrip("v").split(".")[0]) >= 18
        except ValueError:
            nok = False
    checks.append(Check("node", nok, ndetail, "Cài Node.js >= 18: https://nodejs.org"))

    sc = cfg.get("shotcraft_dir")
    sok = bool(sc) and (Path(sc) / "SKILL.md").exists() and (Path(sc) / "gallery/api/library.json").exists()
    checks.append(Check("shotcraft", sok, sc or "chưa cấu hình", INSTALL))

    shared_nm = vconfig.home() / "remotion" / "node_modules" / "remotion"
    checks.append(Check("remotion_deps", shared_nm.exists(), str(shared_nm.parent), INSTALL))

    if not quick:
        pw_dir = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "")) if os.environ.get("PLAYWRIGHT_BROWSERS_PATH") \
            else (Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright" if os.name == "nt"
                  else Path.home() / ".cache/ms-playwright")
        try:
            pok = pw_dir.exists() and any(p.name.startswith("chromium") for p in pw_dir.iterdir())
            detail = str(pw_dir)
        except OSError as e:  # ví dụ sandbox không cho liệt kê thư mục — không làm sập doctor
            pok, detail = False, f"{pw_dir} (không đọc được: {e.__class__.__name__})"
        checks.append(Check("playwright", pok, detail, INSTALL, required=False))

    if os.environ.get("VREMAKE_VERIFIER_CMD"):
        checks.append(Check("verifier", True, "VREMAKE_VERIFIER_CMD", ""))
    else:
        cmd = cfg.get("codex_cmd") or cfg.get("claude_cmd")
        checks.append(Check("verifier", bool(cmd), " ".join(cmd) if cmd else "không có codex/claude CLI",
                            "Cài Codex hoặc Claude Code CLI, hoặc đặt VREMAKE_VERIFIER_CMD. "
                            "Agent có subagent vẫn chạy được.", required=False))

    links = [d for d in cfg.get("skill_links", []) if Path(d).exists()]
    checks.append(Check("skill_links", bool(links), ", ".join(links) or "chưa liên kết vào agent nào",
                        INSTALL, required=False))
    return checks


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    checks = check_all(vconfig.load(), quick=a.quick)
    if a.json:
        print(json.dumps([asdict(c) for c in checks], ensure_ascii=False, indent=2))
    else:
        for c in checks:
            mark = "OK " if c.ok else ("ERR" if c.required else "WARN")
            print(f"[{mark}] {c.name:14} {c.detail}")
            if not c.ok:
                print(f"       → {c.fix}")
    return 0 if all(c.ok for c in checks if c.required) else 1


if __name__ == "__main__":
    sys.exit(main())
