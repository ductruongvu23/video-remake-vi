"""Phân cảnh bằng HAI lệnh (lối nhanh của compose) — thay cho việc tự viết shotlist.json, headlines.json và chạy 5 script.

    python scripts/plan_shots.py --job JOB --brief      # in lời + mốc giờ + danh sách thẻ gọn (đủ để viết plan.txt)
    python scripts/plan_shots.py --job JOB --build [--size 9]
        # JOB/plan.txt → shotlist.json, headlines.json, visuals.json; kiểm không lặp; tạo dự án; áp theme; gói đề bài từng lô

plan.txt, mỗi cảnh một dòng:   ý | thẻ[:kiểu] | chuyển cảnh hoặc - | tiêu đề 2–6 từ | nhãn nhỏ hoặc - | hình phải vẽ
    I01,I02 | orbit-ring-title-open | - | 10 bước xây AI agent | - | tâm "AI agent", 10 thẻ số quay quanh
    I05@2 = cảnh bắt đầu từ câu thứ 2 của ý I05 (chia một ý thành hai cảnh). Dòng trống và dòng # bị bỏ qua.
JOB/theme.json (tuỳ chọn): ghi đè màu của remotion/src/shots/theme.json (bg, ink, dim, line, card, accent, hot, ok, bad, code*, grid).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vremake import config  # noqa: E402

TRANSITIONS = ["fade", "slide-left", "zoom-in", "wipe-right", "slide-up", "blur-in", "zoom-out", "iris", "tilt-in"]
ALL_TRANSITIONS = {"cut", *TRANSITIONS}
TAIL = 0.8


def library() -> dict:
    return json.loads((config.shotcraft_dir() / "gallery" / "api" / "library.json").read_text(encoding="utf-8"))


def _load(job: Path, name: str) -> dict:
    return json.loads((job / name).read_text(encoding="utf-8"))


def brief(job: Path, lib: dict) -> str:
    jd = _load(job, "job.json") if (job / "job.json").exists() else {}
    out = [f"Tỉ lệ {jd.get('aspect', '9:16')}. Lời đọc (ý · giây · câu):"]
    out += [f"{s['idea_id']} {s['start']:.1f}–{s['end']:.1f} {s['text']}" for s in _load(job, "timing.json")["sentences"]]
    out += ["", "Thẻ động tác (tên{kiểu} · dùng cho):"]
    by: dict[str, list[str]] = {}
    for c in lib["cards"]:
        st = [s["key"] for s in c["styles"]]
        by.setdefault(c["category"], []).append(
            c["name"] + ("{" + ",".join(st) + "}" if len(st) > 1 else "") + " · " + re.split(r"[；;。]", c.get("use") or "")[0][:26])
    for cat, rows in by.items():
        out += [f"[{cat}]", *rows]
    return "\n".join(out)


def parse_plan(text: str) -> list[dict]:
    rows = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        f = [x.strip() for x in line.split("|", 5)]
        if len(f) < 6:
            raise ValueError(f"plan.txt dòng {n}: cần 6 cột (ý | thẻ | chuyển cảnh | tiêu đề | nhãn | hình), mới có {len(f)}")
        card, _, style = f[1].partition(":")
        if f[2] not in {"-", ""} | ALL_TRANSITIONS:
            raise ValueError(f"plan.txt dòng {n}: chuyển cảnh '{f[2]}' không có (chọn: {', '.join(sorted(ALL_TRANSITIONS))})")
        rows.append({"ideas": [x.strip() for x in f[0].split(",")], "card": card.strip(), "style": style.strip() or None,
                     "tr": None if f[2] in ("-", "") else f[2], "headline": "" if f[3] == "-" else f[3],
                     "kicker": "" if f[4] == "-" else f[4], "visual": f[5]})
    return rows


def build(rows: list[dict], timing: dict, lib: dict, aspect: str) -> tuple[dict, dict, dict]:
    """(shotlist, headlines, visuals). Mốc cảnh lấy từ câu đầu của ý đầu; chuyển cảnh '-' được xoay vòng, không trùng hai bên."""
    sents = timing["sentences"]
    styles = {c["name"]: [s["key"] for s in c["styles"]] for c in lib["cards"]}
    width = max(2, len(str(len(rows))))
    starts = []
    for r in rows:
        iid, _, k = r["ideas"][0].partition("@")
        mine = [s for s in sents if s["idea_id"] == iid]
        k = int(k or 1)
        if len(mine) < k:
            raise ValueError(f"Ý {iid}: không có câu thứ {k} trong timing.json")
        starts.append(mine[k - 1]["start"])
    if starts != sorted(starts) or len(set(starts)) != len(starts):
        raise ValueError("Các dòng trong plan.txt phải theo thứ tự lời đọc, mỗi cảnh bắt đầu ở một câu khác nhau")
    starts[0] = 0.0
    shots, heads, vis, prev = [], {}, {}, None
    for i, r in enumerate(rows):
        sid = f"S{i + 1:0{width}d}"
        nxt = rows[i + 1]["tr"] if i + 1 < len(rows) else None
        tr = r["tr"] or ("cut" if i == 0 else next(
            t for t in TRANSITIONS[i % len(TRANSITIONS):] + TRANSITIONS if t not in (prev, nxt)))
        prev = tr
        own = styles.get(r["card"], [])
        shots.append({"id": sid, "idea_ids": [x.partition("@")[0] for x in r["ideas"]], "start": round(starts[i], 4),
                      "end": round(starts[i + 1] if i + 1 < len(rows) else sents[-1]["end"] + TAIL, 4), "kind": "card",
                      "card": r["card"], "style_key": r["style"] or (own[0] if own else r["card"]),
                      "transition_in": tr, "clip": None})
        heads[sid] = r["headline"]
        vis[sid] = {"headline": r["headline"], "kicker": r["kicker"], "visual": r["visual"]}
    return {"aspect": aspect, "fps": 60, "shots": shots}, heads, vis


def apply_theme(job: Path) -> bool:
    src, dst = job / "theme.json", job / "remotion" / "src" / "shots" / "theme.json"
    if not src.exists():
        return False
    base, over = json.loads(dst.read_text(encoding="utf-8")), json.loads(src.read_text(encoding="utf-8"))
    bad = set(over) - set(base)
    if bad:
        raise ValueError(f"theme.json có khoá lạ: {', '.join(sorted(bad))} (chỉ nhận: {', '.join(base)})")
    dst.write_text(json.dumps({**base, **over}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", type=Path, required=True)
    ap.add_argument("--brief", action="store_true")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--size", type=int, default=9, help="số cảnh mỗi lô")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    job, lib = a.job.resolve(), library()
    if a.brief or not a.build:
        print(brief(job, lib))
        return 0
    import check_shots
    import compose_batch
    import new_project
    from import_card import register
    from dataclasses import asdict
    jd = _load(job, "job.json")
    timing = _load(job, "timing.json")
    try:
        sl, heads, vis = build(parse_plan((job / "plan.txt").read_text(encoding="utf-8")), timing, lib, jd.get("aspect", "9:16"))
    except ValueError as e:
        print(f"CHƯA ĐẠT: {e}")
        return 1
    for name, obj in (("shotlist.json", sl), ("headlines.json", heads), ("visuals.json", vis)):
        (job / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    issues = check_shots.check(sl, lib, timing)
    (job / "shots_check.json").write_text(json.dumps(
        {"ok": not issues, "remaining_cards": check_shots.remaining_cards(sl, lib), "issues": [asdict(i) for i in issues]},
        ensure_ascii=False, indent=2), encoding="utf-8")
    if issues:
        for i in issues:
            print(f"[{i.code}] {i.shot_id or '-'}: {i.detail}")
        print("KHÔNG ĐẠT — sửa plan.txt rồi chạy lại --build")
        return 1
    new_project.build(job, Path(jd["bgm"]) if jd.get("bgm") else None)
    apply_theme(job)
    register(job / "remotion" / "src" / "shots")
    print(f"ĐẠT · {len(sl['shots'])} cảnh · dự án Remotion đã tạo")
    for b in compose_batch.split(job, a.size):
        print(f"GÓI {b}: {compose_batch.write_pack(job, b)}")
    print("Giao TẤT CẢ các gói trong MỘT lượt, mỗi gói một subagent Sonnet, lời giao: "
          "«Đọc <đường dẫn gói> rồi làm đúng các lượt ghi trong đó.» Không làm gì thêm tới khi mọi lô xong.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
