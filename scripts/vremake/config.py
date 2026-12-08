"""Vị trí cài đặt và file cấu hình ~/.video-remake-vi/config.json."""
from __future__ import annotations

import json
import os
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parents[2]


def home() -> Path:
    return Path(os.environ.get("VREMAKE_HOME", Path.home() / ".video-remake-vi"))


def config_path() -> Path:
    return home() / "config.json"


def load() -> dict:
    p = config_path()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save(cfg: dict) -> None:
    home().mkdir(parents=True, exist_ok=True)
    config_path().write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def ffmpeg() -> str:
    cfg = load()
    if cfg.get("ffmpeg") and Path(cfg["ffmpeg"]).exists():
        return cfg["ffmpeg"]
    import imageio_ffmpeg
    try:
        return imageio_ffmpeg.get_ffmpeg_exe()
    except RuntimeError:
        # Lần chạy đầu, trình diệt virus quét file exe 100 MB làm imageio_ffmpeg
        # tưởng ffmpeg hỏng (hết thời gian thử). Lấy thẳng file trong gói.
        bins = Path(imageio_ffmpeg.__file__).parent / "binaries"
        found = sorted(p for p in bins.glob("ffmpeg*") if p.suffix in ("", ".exe"))
        if found:
            return str(found[-1])
        raise


def shotcraft_dir() -> Path:
    cfg = load()
    for cand in [cfg.get("shotcraft_dir"), Path.home() / ".codex/skills/video-shotcraft",
                 home() / "video-shotcraft"]:
        if cand and (Path(cand) / "SKILL.md").exists():
            return Path(cand)
    raise FileNotFoundError("Không tìm thấy video-shotcraft. Chạy lại install.")
