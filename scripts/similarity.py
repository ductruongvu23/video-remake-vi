"""Đo độ giống lời nói giữa kịch bản và bản chép lời gốc (chuỗi từ, difflib).

Dùng khi người dùng hỏi "giống gốc bao nhiêu %" hoặc muốn kịch bản "khác cách nói, còn ~80%".
Con số tính trên transcript.json thô: tên riêng whisper nghe sai rồi được sửa (asr_corrections.json)
cũng bị tính là khác, nên % thật về cách nói còn cao hơn một chút.

    PY scripts/similarity.py --job JOB [--script KHÁC.md] [--against CŨ.md]
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_TAG = re.compile(r"^\s*\[I\d+\]\s*")


def words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def script_text(path: Path) -> str:
    return " ".join(_TAG.sub("", line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip())


def ratio(a: list[str], b: list[str]) -> float:
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--job", required=True, type=Path)
    ap.add_argument("--script", type=Path, help="kịch bản cần đo (mặc định JOB/script.vi.md)")
    ap.add_argument("--against", type=Path, help="so thêm với một kịch bản khác (vd. bản trước)")
    a = ap.parse_args(argv)
    job = a.job
    tr = json.loads((job / "transcript.json").read_text(encoding="utf-8"))
    src = words(" ".join(s["text"] for s in tr["segments"]))
    scr = words(script_text(a.script or job / "script.vi.md"))
    print(f"GIỐNG GỐC {100 * ratio(src, scr):.1f}% · từ gốc {len(src)} · từ kịch bản {len(scr)}")
    if a.against:
        old = words(script_text(a.against))
        print(f"GIỐNG {a.against.name} {100 * ratio(old, scr):.1f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
