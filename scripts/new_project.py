"""Tạo/cập nhật dự án Remotion của một job: JOB/remotion.

    python scripts/new_project.py --job JOB [--bgm PATH]

- Chép khung từ ROOT/remotion (ghi đè file khung; giữ nguyên src/shots/index.ts, art.tsx, things.tsx và các cảnh agent viết).
- node_modules: junction/symlink tới ~/.video-remake-vi/remotion/node_modules (cài một lần cho mọi job).
- public/: narration.wav, clip quay màn hình, BGM — đổi sang tên ASCII; ghi public/props.json.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vremake import config, schemas  # noqa: E402

TEMPLATE = config.PACKAGE_DIR / "remotion"
KEEP_IF_EXISTS = {"src/shots/index.ts", "src/shots/theme.json", "src/shots/art.tsx", "src/shots/things.tsx"}


def ascii_name(name: str) -> str:
    stem, ext = os.path.splitext(name)
    s = unicodedata.normalize("NFKD", stem.replace("đ", "d").replace("Đ", "D"))
    s = s.encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "file"
    return s + ext.lower()


def _copy_template(dst: Path) -> None:
    for root, dirs, files in os.walk(TEMPLATE):
        if Path(root) == TEMPLATE:
            dirs[:] = [d for d in dirs if d not in ("node_modules", "out", "public")]
        for fn in files:
            src = Path(root) / fn
            rel = src.relative_to(TEMPLATE)
            target = dst / rel
            if rel.as_posix() in KEEP_IF_EXISTS and target.exists():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)


def _link_node_modules(proj: Path) -> None:
    nm = proj / "node_modules"
    if nm.exists():
        return
    shared = config.home() / "remotion" / "node_modules"
    if not shared.exists():
        raise FileNotFoundError(f"Chưa cài Remotion dùng chung ({shared}). Chạy lại install.")
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(nm), str(shared)], check=True, capture_output=True)
    else:
        nm.symlink_to(shared, target_is_directory=True)


def build(job: Path, bgm: Path | None = None, link_node_modules: bool = True) -> Path:
    job = Path(job).resolve()
    proj = job / "remotion"
    _copy_template(proj)
    if link_node_modules:
        _link_node_modules(proj)
    pub = proj / "public"
    (pub / "clips").mkdir(parents=True, exist_ok=True)
    shutil.copy2(job / "narration.wav", pub / "narration.wav")
    shotlist = json.loads((job / "shotlist.json").read_text(encoding="utf-8"))
    timing = json.loads((job / "timing.json").read_text(encoding="utf-8"))
    for shot in shotlist["shots"]:
        if shot.get("clip"):
            src = (job / shot["clip"]) if not Path(shot["clip"]).is_absolute() else Path(shot["clip"])
            name = ascii_name(src.name)
            shutil.copy2(src, pub / "clips" / name)
            shot["clip"] = f"clips/{name}"
    bgm_rel = None
    if bgm:
        bgm_rel = "bgm" + Path(bgm).suffix.lower()
        shutil.copy2(bgm, pub / bgm_rel)
    props = {"shotlist": shotlist, "timing": timing, "audio": "narration.wav", "bgm": bgm_rel,
             "branding": _branding_props(job, pub)}
    (pub / "props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    return proj


def _branding_props(job: Path, pub: Path) -> dict | None:
    """job.json → branding cho Remotion: chép logo, outro.wav và tiếng intro vào public/ (tên ASCII cố định)."""
    from vremake import branding
    jj = job / "job.json"
    b = branding.of_job(json.loads(jj.read_text(encoding="utf-8"))) if jj.exists() else None
    for old in list(pub.glob("logo.*")) + [pub / "outro.wav"]:
        old.unlink(missing_ok=True)
    if b is None or not (b.get("logo") or b.get("intro") or b.get("outro")):
        return None
    out = {"channel": b.get("channel"), "logo": None, "intro": None, "outro": None}
    sfx = pub / "intro_sfx.wav"
    if b.get("intro"):
        it = dict(b["intro"])
        it["sfx"] = None
        if it.get("sound", True):
            from vremake import intro_sfx
            intro_sfx.write(sfx, float(it["seconds"]))  # chỉ ghi khi đổi → không làm render lại tiếng
            it["sfx"] = "intro_sfx.wav"
        out["intro"] = it
    if not (out["intro"] or {}).get("sfx"):
        sfx.unlink(missing_ok=True)
    if b.get("logo"):
        src = Path(b["logo"]["path"])
        if not src.exists():
            raise FileNotFoundError(f"Không thấy logo: {src} (sửa bằng vremake_cli.py brief)")
        name = "logo" + src.suffix.lower()
        shutil.copy2(src, pub / name)
        out["logo"] = {**b["logo"], "path": name}
    if b.get("outro"):
        ot = dict(b["outro"])
        wav = job / "outro.wav"
        if ot.get("voice"):
            if not wav.exists():
                raise FileNotFoundError("Outro cần đọc thành tiếng nhưng chưa có outro.wav — chạy narrate.py --job JOB "
                                        "--outro-only")
            shutil.copy2(wav, pub / "outro.wav")
            ot["audio"] = "outro.wav"
        else:
            ot["audio"] = None
        out["outro"] = ot
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", type=Path, required=True)
    ap.add_argument("--bgm", type=Path)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    schemas.load(a.job / "shotlist.json", "shotlist")
    schemas.load(a.job / "timing.json", "timing")
    bgm = a.bgm
    jj = a.job / "job.json"
    if bgm is None and jj.exists():
        b = json.loads(jj.read_text(encoding="utf-8")).get("bgm")
        bgm = Path(b) if b else None
    proj = build(a.job, bgm)
    print(f"OK dự án Remotion: {proj}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
