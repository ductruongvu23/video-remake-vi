"""Kiểm tra phân cảnh: animation không lặp (quy tắc A), phủ đủ ý, thời gian liền mạch.

    python scripts/check_shots.py --job JOB [--library PATH]

Ghi JOB/shots_check.json. Thoát 0 nếu đạt, 1 nếu có lỗi.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vremake import config, schemas  # noqa: E402

FRAME = 1 / 60


@dataclass
class Issue:
    code: str
    shot_id: str | None
    detail: str


def _lib(library: dict) -> dict[str, set[str]]:
    return {c["name"]: {s["key"] for s in c.get("styles", [])} | {c["name"]} for c in library["cards"]}


def check(shotlist: dict, library: dict, timing: dict) -> list[Issue]:
    issues: list[Issue] = []
    lib = _lib(library)
    shots = shotlist["shots"]
    seen: dict[str, str] = {}
    for s in shots:
        if s["kind"] == "card":
            card = s["card"]
            if card not in lib:
                issues.append(Issue("UNKNOWN_CARD", s["id"], f"thẻ '{card}' không có trong library.json"))
            else:
                if s["style_key"] and s["style_key"] not in lib[card]:
                    issues.append(Issue("UNKNOWN_STYLE", s["id"], f"style '{s['style_key']}' không thuộc thẻ '{card}'"))
                if card in seen:
                    issues.append(Issue("DUP_CARD", s["id"], f"thẻ '{card}' đã làm chủ đạo ở cảnh {seen[card]}"))
                else:
                    seen[card] = s["id"]
        elif not s.get("clip"):
            issues.append(Issue("PLAYWRIGHT_NO_CLIP", s["id"], "cảnh quay màn hình thiếu file clip"))
    for a, b in zip(shots, shots[1:]):
        if a["transition_in"] == b["transition_in"]:
            issues.append(Issue("SAME_TRANSITION_ADJACENT", b["id"],
                                f"chuyển cảnh '{b['transition_in']}' trùng với cảnh liền trước {a['id']}"))
        if abs(a["end"] - b["start"]) > FRAME:
            issues.append(Issue("GAP_OR_OVERLAP", b["id"], f"{a['id']} kết thúc {a['end']}s nhưng {b['id']} bắt đầu {b['start']}s"))
    if shots and abs(shots[0]["start"]) > FRAME:
        issues.append(Issue("GAP_OR_OVERLAP", shots[0]["id"], "cảnh đầu phải bắt đầu ở 0s"))
    last_speech = max(s["end"] for s in timing["sentences"])
    if shots and shots[-1]["end"] + FRAME < last_speech:
        issues.append(Issue("GAP_OR_OVERLAP", shots[-1]["id"], f"cảnh cuối kết thúc trước lời đọc cuối ({last_speech}s)"))
    covered = {i for s in shots for i in s["idea_ids"]}
    for iid in dict.fromkeys(t["idea_id"] for t in timing["sentences"]):
        if iid not in covered:
            issues.append(Issue("IDEA_UNCOVERED", None, f"ý {iid} không có cảnh nào"))
    return issues


def check_imported_styles(job: Path, shotlist: dict) -> list[Issue]:
    """Cảnh đã import: file component trong shots/<id>.tsx phải khớp style_key (thẻ nhiều kiểu)."""
    from import_card import component_files, file_for_style
    shots_dir = job / "remotion" / "src" / "shots"
    issues: list[Issue] = []
    for s in shotlist["shots"]:
        w = shots_dir / f"{s['id']}.tsx"
        if s["kind"] != "card" or not w.exists():
            continue
        cdir = shots_dir / "cards" / s["card"]
        files = [p for p in cdir.rglob("*") if p.is_file()] if cdir.exists() else []
        comps = component_files(files)
        if len(comps) <= 1:
            continue
        m = re.search(rf"from\s+['\"]\./cards/{re.escape(s['card'])}/([^'\"]+)['\"]", w.read_text(encoding="utf-8"))
        want = file_for_style(files, s["style_key"])
        if m and want is not None and Path(m.group(1)).name != want.stem:
            issues.append(Issue("STYLE_COMPONENT_MISMATCH", s["id"],
                                f"style '{s['style_key']}' cần {want.stem} nhưng {w.name} import {Path(m.group(1)).name}"
                                f" — sửa style_key cho đúng kiểu đang dùng, hoặc xoá {w.name} và chạy lại import_card.py"))
    return issues


def remaining_cards(shotlist: dict, library: dict) -> int:
    used = {s["card"] for s in shotlist["shots"] if s["kind"] == "card"}
    return len([c for c in library["cards"] if c["name"] not in used])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", type=Path, required=True)
    ap.add_argument("--library", type=Path)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    lib_path = a.library or config.shotcraft_dir() / "gallery" / "api" / "library.json"
    library = json.loads(lib_path.read_text(encoding="utf-8"))
    shotlist = schemas.load(a.job / "shotlist.json", "shotlist")
    timing = schemas.load(a.job / "timing.json", "timing")
    issues = check(shotlist, library, timing) + check_imported_styles(a.job.resolve(), shotlist)
    rem = remaining_cards(shotlist, library)
    (a.job / "shots_check.json").write_text(json.dumps(
        {"ok": not issues, "remaining_cards": rem, "issues": [asdict(i) for i in issues]},
        ensure_ascii=False, indent=2), encoding="utf-8")
    for i in issues:
        print(f"[{i.code}] {i.shot_id or '-'}: {i.detail}")
    print(("ĐẠT" if not issues else f"KHÔNG ĐẠT: {len(issues)} lỗi") + f" — còn {rem} thẻ chưa dùng")
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())
