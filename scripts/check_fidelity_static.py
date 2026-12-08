"""Kiểm tra máy móc bản viết lại so với ý gốc (không cần AI).

    python scripts/check_fidelity_static.py --job JOB

Đọc JOB/transcript.json, JOB/ideas.json, JOB/script.vi.md, JOB/keep_names.txt (tuỳ chọn,
mỗi dòng một tên riêng phải giữ). Ghi JOB/fidelity_static.json. Thoát 0 nếu đạt, 1 nếu có lỗi.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vremake import schemas  # noqa: E402

TAG = re.compile(r"^\[(I\d{2,3})\]\s*(.+)$")
MATH = re.compile(r"√\s*\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?\s*\^\s*\d+")
NUM = re.compile(r"\d+(?:[.,]\d+)*")


@dataclass
class Sentence:
    idx: int
    idea_id: str | None
    text: str


@dataclass
class Issue:
    code: str
    idea_id: str | None
    detail: str


def parse_script(md: str) -> list[Sentence]:
    out: list[Sentence] = []
    for line in md.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = TAG.match(line)
        out.append(Sentence(len(out), m.group(1) if m else None, (m.group(2) if m else line).strip()))
    return out


def _canon(tok: str) -> str:
    tok = tok.replace(" ", "")
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", tok):  # 1.000 / 1.000.000 → hàng nghìn
        return tok.replace(".", "")
    return tok.replace(",", ".")


def numbers(text: str) -> set[str]:
    found: set[str] = set()
    for m in MATH.finditer(text):
        found.add(_canon(m.group(0)))
    rest = MATH.sub(" ", text)
    for m in NUM.finditer(rest):
        found.add(_canon(m.group(0)))
    return found


def check(transcript: dict, ideas: dict, script_md: str, keep_names: list[str]) -> list[Issue]:
    issues: list[Issue] = []
    sents = parse_script(script_md)
    ids = [i["id"] for i in ideas["ideas"]]
    known = set(ids)
    for s in sents:
        if s.idea_id is None:
            issues.append(Issue("UNTAGGED", None, f"dòng {s.idx + 1} thiếu mã ý: {s.text[:60]}"))
        elif s.idea_id not in known:
            issues.append(Issue("UNKNOWN_ID", s.idea_id, f"mã ý không có trong ideas.json: {s.text[:60]}"))
    used = [s.idea_id for s in sents if s.idea_id in known]
    for i in ids:
        if i not in used:
            issues.append(Issue("MISSING_IDEA", i, "ý không xuất hiện trong kịch bản"))
    order = {i: n for n, i in enumerate(ids)}
    for a, b in zip(used, used[1:]):
        if order[b] < order[a]:
            issues.append(Issue("ORDER", b, f"{b} đứng sau {a}: sai thứ tự ý"))
    src = " ".join(seg["text"] for seg in transcript["segments"])
    script_text = " ".join(s.text for s in sents)
    have = numbers(script_text)
    for n in sorted(numbers(src) - have):
        issues.append(Issue("MISSING_NUMBER", None, f"số/biểu thức '{n}' có trong bản gốc nhưng không có trong kịch bản"))
    low = script_text.lower()
    for name in keep_names:
        if name.strip() and name.lower() in src.lower() and name.lower() not in low:
            issues.append(Issue("MISSING_NAME", None, f"thiếu tên riêng '{name}'"))
    return issues


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", type=Path, required=True)
    a = ap.parse_args()
    job = a.job
    tr = schemas.load(job / "transcript.json", "transcript")
    ideas = schemas.load(job / "ideas.json", "ideas")
    md = (job / "script.vi.md").read_text(encoding="utf-8")
    kp = job / "keep_names.txt"
    names = kp.read_text(encoding="utf-8").splitlines() if kp.exists() else []
    issues = check(tr, ideas, md, names)
    (job / "fidelity_static.json").write_text(
        json.dumps({"ok": not issues, "issues": [asdict(i) for i in issues]}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    for i in issues:
        print(f"[{i.code}] {i.idea_id or '-'}: {i.detail}")
    print("ĐẠT" if not issues else f"KHÔNG ĐẠT: {len(issues)} lỗi")
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())
