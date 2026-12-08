"""Theo dõi bước đã xong của một job; phát hiện input đổi để chạy lại."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from . import schemas

STEPS = ["transcribe", "ideas", "rewrite", "fidelity", "narrate", "shotlist", "render"]


def _hash(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(job: Path) -> dict:
    p = Path(job) / "state.json"
    if not p.exists():
        return {"steps": {}}
    data = json.loads(p.read_text(encoding="utf-8"))
    schemas.validate(data, "state")
    return data


def _save(job: Path, data: dict) -> None:
    schemas.dump(data, Path(job) / "state.json", "state")


def _rel(job: Path, p: Path) -> str:
    p = Path(p).resolve()
    try:
        return p.relative_to(Path(job).resolve()).as_posix()
    except ValueError:
        return str(p)


def mark_done(job: Path, step: str, inputs: list[Path], outputs: list[Path]) -> None:
    if step not in STEPS:
        raise ValueError(f"bước không hợp lệ: {step}")
    data = load(job)
    data["steps"][step] = {
        "inputs": {_rel(job, p): _hash(Path(p)) for p in inputs},
        "outputs": {_rel(job, p): _hash(Path(p)) for p in outputs},
        "done_at": datetime.now(timezone.utc).isoformat(),
    }
    _save(job, data)


def _path(job: Path, rel: str) -> Path:
    return Path(rel) if Path(rel).is_absolute() else Path(job) / rel


def _fresh(job: Path, rec: dict) -> bool:
    # Output bị người dùng sửa tay vẫn hợp lệ (vd. sửa script.vi.md); chỉ cần còn tồn tại.
    # Input đổi hash thì bước phải chạy lại.
    if any(not _path(job, rel).exists() for rel in rec["outputs"]):
        return False
    for rel, digest in rec["inputs"].items():
        p = _path(job, rel)
        if not p.exists() or _hash(p) != digest:
            return False
    return True


def next_step(job: Path) -> str | None:
    """Bước đầu tiên chưa xong hoặc bị cũ; bước cũ kéo theo mọi bước sau."""
    steps = load(job)["steps"]
    for step in STEPS:
        rec = steps.get(step)
        if rec is None or not _fresh(job, rec):
            return step
    return None
