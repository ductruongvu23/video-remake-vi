"""Được install.ps1/install.sh gọi: tải sẵn model và ghi config.json.

    python scripts/setup_config.py --shotcraft DIR --whisper-model M [--link DIR ...] [--skip-models]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
from vremake import config as vconfig  # noqa: E402


def prefetch(whisper_model: str) -> None:
    print(f"- Tải model chép lời {whisper_model} ...", flush=True)
    from faster_whisper import WhisperModel
    WhisperModel(whisper_model, device="cpu", compute_type="int8")
    print("- Tải model VieNeu-TTS V3 Turbo ...", flush=True)
    from vieneu import Vieneu
    tts = Vieneu()
    tts.infer("xin chào", voice="Hải Đăng")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shotcraft", required=True)
    ap.add_argument("--whisper-model", default="large-v3-turbo")
    ap.add_argument("--link", action="append", default=[])
    ap.add_argument("--skip-models", action="store_true")
    a = ap.parse_args()

    import doctor
    import imageio_ffmpeg

    if not a.skip_models:
        prefetch(a.whisper_model)
    # Chép ffmpeg ra đường dẫn ngắn: Windows từ chối chạy exe có đường dẫn quá dài (WinError 206).
    import shutil
    vconfig.home().joinpath("bin").mkdir(parents=True, exist_ok=True)
    ff_dst = vconfig.home() / "bin" / ("ffmpeg.exe" if sys.platform == "win32" else "ffmpeg")
    if not ff_dst.exists():
        cfg0 = vconfig.load()
        cfg0.pop("ffmpeg", None)
        vconfig.save(cfg0)
        shutil.copy2(vconfig.ffmpeg(), ff_dst)
    cfg = vconfig.load()
    cfg.update({
        "venv": str(Path(sys.executable).resolve().parents[1]),
        "ffmpeg": str(ff_dst),
        "shotcraft_dir": str(Path(a.shotcraft).resolve()),
        "whisper_model": a.whisper_model,
        "codex_cmd": doctor.find_codex(),
        "claude_cmd": doctor.find_claude(),
        "skill_links": sorted(set(a.link)),
        "package_dir": str(ROOT),
    })
    vconfig.save(cfg)
    print(f"- Đã ghi {vconfig.config_path()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
