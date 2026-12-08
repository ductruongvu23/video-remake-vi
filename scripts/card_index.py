"""Bảng thẻ cảnh quay của video-shotcraft, loại các thẻ job đã dùng (quy tắc A).

    python scripts/card_index.py [--job JOB] [--category data] [--shotcraft DIR]

Cột: name | category | energy | duration | use | styles | card file.
`use`/`summary` giữ nguyên văn (tiếng Trung) — agent tự đọc, rồi mở file thẻ để đọc toàn văn.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vremake import config  # noqa: E402


def used_cards(shotlist: dict) -> set[str]:
    return {s["card"] for s in shotlist.get("shots", []) if s.get("kind") == "card" and s.get("card")}


def rows(library: dict, used: set[str], category: str | None = None) -> list[dict]:
    out = []
    for c in library["cards"]:
        if c["name"] in used or (category and c.get("category") != category):
            continue
        out.append({"name": c["name"], "category": c.get("category", ""), "energy": c.get("energy", ""),
                    "duration": c.get("duration", ""), "use": c.get("use", ""),
                    "styles": [s["key"] for s in c.get("styles", [])], "source": c.get("source", "")})
    return out


def render(rs: list[dict]) -> str:
    lines = ["| name | category | energy | duration | use | styles | card file |", "|---|---|---|---|---|---|---|"]
    for r in rs:
        cells = [r["name"], r["category"], r["energy"], r["duration"], r["use"], ", ".join(r["styles"]), r["source"]]
        lines.append("| " + " | ".join(str(x).replace("|", "/").replace("\n", " ") for x in cells) + " |")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", type=Path)
    ap.add_argument("--category")
    ap.add_argument("--shotcraft", type=Path)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sc = a.shotcraft or config.shotcraft_dir()
    library = json.loads((sc / "gallery" / "api" / "library.json").read_text(encoding="utf-8"))
    used: set[str] = set()
    if a.job and (a.job / "shotlist.json").exists():
        used = used_cards(json.loads((a.job / "shotlist.json").read_text(encoding="utf-8")))
    rs = rows(library, used, a.category)
    print(f"video-shotcraft: {sc}\nĐã dùng {len(used)} thẻ; còn {len(rs)} thẻ phù hợp.\n")
    print(render(rs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
