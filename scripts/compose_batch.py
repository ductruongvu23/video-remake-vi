"""Giao việc sửa cảnh (compose mục 5–6) cho PHIÊN CON theo lô — phiên chính không phải đọc mã từng thẻ.

    python scripts/compose_batch.py --job JOB --split [--size 8]           # gợi ý chia lô: S01-S08, S09-S16…
    python scripts/compose_batch.py --job JOB --shots S01-S08 --print-prompt > JOB/batch-S01-S08.prompt.md  # cho subagent
    python scripts/compose_batch.py --job JOB --shots S01-S08 --run [--runner auto|codex|claude]  # tự mở phiên con

Vì sao: mỗi lệnh agent chạy đều đọc lại toàn bộ ngữ cảnh. Sửa 40–50 cảnh trong một phiên làm ngữ cảnh phình tới
~400k token và bị đọc lại hàng trăm lần. Mỗi phiên con bắt đầu gọn (~30k), sửa xong một lô rồi chỉ trả vài dòng.
Phiên con chỉ được sửa shots/<cảnh>.tsx và thư mục thẻ cảnh đó import — các lô không đụng file của nhau.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vremake import config  # noqa: E402
from lint_cards import parse_shots  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT = 3600


def _py() -> str:
    return sys.executable


def card_dirs(shots_dir: Path, sid: str) -> list[str]:
    f = shots_dir / f"{sid}.tsx"
    if not f.exists():
        return []
    return sorted(set(re.findall(r"""from\s+['"]\./cards/([^/'"]+)""", f.read_text(encoding="utf-8"))))


def split(job: Path, size: int) -> list[str]:
    sl = json.loads((job / "shotlist.json").read_text(encoding="utf-8"))
    ids = [s["id"] for s in sl["shots"] if s["kind"] == "card"]
    out = []
    for k in range(0, len(ids), size):
        part = ids[k:k + size]
        out.append(part[0] if len(part) == 1 else f"{part[0]}-{part[-1]}" if _contiguous(part) else ",".join(part))
    return out


def _contiguous(ids: list[str]) -> bool:
    nums = [int(re.sub(r"\D", "", i) or -1) for i in ids]
    return all(b == a + 1 for a, b in zip(nums, nums[1:])) and all(re.fullmatch(r"S\d+", i) for i in ids)


def build_prompt(job: Path, shots: set[str]) -> str:
    sl = json.loads((job / "shotlist.json").read_text(encoding="utf-8"))
    sents = json.loads((job / "timing.json").read_text(encoding="utf-8"))["sentences"]
    shots_dir = job / "remotion" / "src" / "shots"
    sc = config.shotcraft_dir()
    rows, own = [], []
    for s in sl["shots"]:
        if s["id"] not in shots:
            continue
        words = " ".join(x["text"] for x in sents if x["end"] > s["start"] and x["start"] < s["end"])
        dirs = card_dirs(shots_dir, s["id"])
        own += [f"remotion/src/shots/{s['id']}.tsx"] + [f"remotion/src/shots/cards/{d}/" for d in dirs]
        md = ""
        if sc and s["card"]:
            try:
                from import_card import card_source
                md = str(card_source(sc, s["card"])[0])
            except (SystemExit, Exception):  # noqa: BLE001
                md = "(không tìm thấy file thẻ)"
        rows.append(f"- **{s['id']}** {s['start']:.1f}–{s['end']:.1f} s ({s['end'] - s['start']:.1f} s) · thẻ `{s['card']}`"
                    f" · style `{s['style_key']}` · ý {', '.join(s['idea_ids'])}\n"
                    f"  lời đọc: «{words}»\n  file thẻ: {md}")
    ids = ",".join(s["id"] for s in sl["shots"] if s["id"] in shots)
    py, j = f'"{_py()}"', f'"{job}"'
    return f"""Bạn là phiên con sửa cảnh cho một video dựng lại bằng tiếng Việt (bộ skill video-remake-vi).
Job: {job}. Tỉ lệ khung: {sl['aspect']}. Bảng màu/font: đọc {job / 'design.md'}.

## Nhiệm vụ
Sửa các cảnh sau cho đúng quy tắc ở {ROOT / 'skills/compose/SKILL.md'} — đọc **mục 5 (các điểm 1–8)** và **mục 6**
trước khi sửa. Mở file thẻ đọc toàn văn trước khi chỉnh cảnh dùng thẻ đó.

{chr(10).join(rows)}

## Chỉ được sửa các file/thư mục này (đường dẫn tương đối với job)
{chr(10).join('- ' + o for o in dict.fromkeys(own))}
Không sửa file khác (shotlist.json, timing.json, cảnh/thẻ của lô khác, src/shots/index.ts, khung Remake…).
Không xoá hay nhập lại thẻ. Cần đổi thẻ → không tự đổi, ghi vào báo cáo.

## Lệnh (chạy ở tiền cảnh, đợi xong)
1. Dò chữ sót tới khi SẠCH: {py} "{ROOT / 'scripts/lint_cards.py'}" --job {j} --shots {ids}
2. Kiểm kiểu: cd "{job / 'remotion'}" ; npx tsc --noEmit   (lỗi ở file của lô khác thì bỏ qua, ghi vào báo cáo)
3. Ảnh tự kiểm: node "{ROOT / 'scripts/render.mjs'}" still --job {j} --shots {ids} --prefix b1
   → XEM các bảng gộp `stills/b1-sheet-*.jpg` (mở ảnh lẻ `stills/b1-<cảnh>.png` khi cần soi chữ nhỏ), sửa, chụp lại
   với --prefix b2 (tối đa 3 lượt).

## Trả lời
Tối đa 12 dòng, mỗi cảnh một dòng: `S01: xong` hoặc `S01: còn <vấn đề ngắn>`; thêm 1 dòng nếu cần phiên chính quyết
(đổi thẻ, gộp cảnh…). Không dán mã, không dán log.
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", type=Path, required=True)
    ap.add_argument("--shots", help="S01-S08 hoặc S01,S03")
    ap.add_argument("--split", action="store_true", help="gợi ý chia lô theo shotlist")
    ap.add_argument("--size", type=int, default=8)
    ap.add_argument("--print-prompt", action="store_true")
    ap.add_argument("--run", action="store_true", help="mở phiên con mới (codex hoặc claude), được sửa file trong job")
    ap.add_argument("--runner", choices=["auto", "codex", "claude"], default="auto",
                    help="auto: codex trước, rỗng/hết quota thì claude -p (model: VREMAKE_BATCH_MODEL, mặc định sonnet)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    job = a.job.resolve()
    if a.split:
        for b in split(job, a.size):
            print(b)
        return 0
    if not a.shots:
        raise SystemExit("Cần --shots (hoặc --split)")
    shots = parse_shots(a.shots)
    prompt = build_prompt(job, shots)
    if a.print_prompt or not a.run:
        print(prompt)
        return 0
    runners = runner_cmds(config.load(), job, a.runner)
    if not runners:
        print("Không có codex/claude để mở phiên con — dùng subagent: --print-prompt rồi giao cho subagent.")
        return 2
    log = job / f"batch-{a.shots.replace(',', '_')}.log"
    parts, rc = [], 1
    for kind, cmd in runners:
        try:
            r = subprocess.run(cmd, input=prompt.encode("utf-8"), capture_output=True, timeout=TIMEOUT, cwd=job)
        except (OSError, subprocess.TimeoutExpired) as e:
            parts.append(f"=== {kind}: {e}")
            continue
        out = r.stdout.decode("utf-8", "replace")
        err = r.stderr.decode("utf-8", "replace")
        parts.append(f"=== {kind} (mã {r.returncode})\n{out}\n--- stderr ---\n{err}")
        if out.strip() and not quota_hit(out + err):
            rc = 0 if r.returncode == 0 else 1
            tail = [x for x in out.strip().splitlines() if x.strip()][-14:]
            print(f"[{kind}]\n" + "\n".join(tail))
            break
        print(f"Phiên con {kind} không chạy được (rỗng/hết quota) — thử lối kế tiếp.")
    log.write_text("\n".join(parts), encoding="utf-8")
    print(f"(log đầy đủ: {log})")
    return rc


_QUOTA = re.compile(r"usage limit|rate limit|quota|exceeded your|credit balance", re.I)


def quota_hit(text: str) -> bool:
    return bool(_QUOTA.search(text[-4000:]))


def runner_cmds(cfg: dict, job: Path, pref: str) -> list[tuple[str, list[str]]]:
    """Lệnh mở phiên con theo thứ tự thử. auto: codex trước, hết quota/rỗng thì claude."""
    out = []
    if cfg.get("codex_cmd") and pref in ("auto", "codex"):
        # Ảnh tự kiểm (render.mjs still) cần tải font Google → sandbox phải cho mạng (lượt chạy thật 2026-12-08:
        # ERR_NETWORK_ACCESS_DENIED khi thiếu cờ này).
        out.append(("codex", [*cfg["codex_cmd"], "exec", "--skip-git-repo-check", "--sandbox", "workspace-write",
                              "-c", "sandbox_workspace_write.network_access=true", "-C", str(job), "-"]))
    if cfg.get("claude_cmd") and pref in ("auto", "claude"):
        import os
        model = os.environ.get("VREMAKE_BATCH_MODEL", "sonnet")
        # Chỉ cho sửa file và chạy lệnh trong job (lint, tsc, render still); không bỏ qua hỏi quyền toàn cục.
        out.append(("claude", [*cfg["claude_cmd"], "-p", "--output-format", "text", "--model", model,
                               "--permission-mode", "acceptEdits", "--add-dir", str(job),
                               "--allowedTools", "Read,Edit,Write,Glob,Grep,Bash"]))
    return out


if __name__ == "__main__":
    sys.exit(main())
