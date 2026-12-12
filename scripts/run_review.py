"""Rà soát độc lập bản dựng: mở một phiên agent MỚI xem khung từng cảnh + báo cáo, chấm theo final-review của shotcraft.

    python scripts/run_review.py --job JOB [--has-subagent] [--print-prompt]
    python scripts/run_review.py --job JOB --from-file RESULT.txt

- Vòng đầu: rà toàn bộ, xem BẢNG GỘP review/sheets/*.jpg (6 cảnh một tấm) thay vì từng ảnh.
- Từ vòng 2 (đã có review.json và render theo đoạn): chỉ rà các đoạn có khoá đổi trong segments/manifest.json,
  giữ lỗi cũ của các cảnh không đổi. --full để rà lại toàn bộ.
- Thoát 0: không có lỗi nặng; 1: có lỗi nặng (sửa rồi render lại); 2: không mở được phiên mới / cần subagent.
- Kết quả ghi JOB/review.json và mục "Rà soát độc lập" trong JOB/report.md.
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
from run_verifier import resolve_verifier  # noqa: E402

TIMEOUT = 900
INPUTS = ["report.md", "shotlist.json", "script.vi.md", "timing.json", "design.md"]
SECTION = "## Rà soát độc lập"


def images(job: Path, names: set[str] | None = None) -> list[Path]:
    """Ảnh khung lẻ review/<cảnh>.jpg (lọc theo tên cảnh nếu có)."""
    return sorted(p for p in (job / "review").glob("*.jpg") if names is None or p.stem in names)


def sheets(job: Path) -> list[Path]:
    """Bảng gộp review/sheets/sheet-N.jpg (vremake_cli.py report tạo) — xem một lần thay vì từng ảnh."""
    return sorted((job / "review" / "sheets").glob("sheet-*.jpg"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0))


def seg_keys(job: Path) -> dict[str, str]:
    """Khoá từng đoạn của lần render gần nhất (render.mjs → segments/manifest.json); {} nếu render cả video một lượt."""
    p = job / "segments" / "manifest.json"
    if not p.exists():
        return {}
    return {k: v.get("key", "") for k, v in json.loads(p.read_text(encoding="utf-8")).get("segments", {}).items()}


def changed_since_review(job: Path) -> tuple[set[str] | None, dict | None]:
    """(các đoạn đổi so với lần rà trước, review trước) — None = phải rà toàn bộ (chưa rà / không có khoá đoạn)."""
    p = job / "review.json"
    if not p.exists():
        return None, None
    prev = json.loads(p.read_text(encoding="utf-8"))
    old, cur = prev.get("segment_keys") or {}, seg_keys(job)
    if not old or not cur:
        return None, prev
    return {n for n, k in cur.items() if old.get(n) != k}, prev


RULES = """1. Chữ trên hình là tiếng Việt đúng dấu, không còn chữ Anh/Trung thừa từ demo mẫu (tên riêng, tên engine, lệnh được phép).
2. Không còn logo/tên thương hiệu của thư viện mẫu (video-shotcraft, Shotcraft...). Logo/tên KÊNH của người dùng
   (dòng "Nhận diện kênh" trong report.md) là được phép.
3. Nội dung hình khớp ý của câu thoại cùng thời điểm (script.vi.md + timing.json), không thêm thông tin sai.
   Đọc TỪNG nhãn chữ trên hình: phân nhóm, sơ đồ, mũi tên, thứ tự phải đúng quan hệ trong lời (ví dụ tên engine
   không được xếp dưới nhánh "công việc"). Sai quan hệ/phân nhóm là lỗi "nang".
4. Không cảnh nào trùng thẻ animation; hai cảnh liền nhau không cùng chuyển cảnh (xem report.md).
5. Bố cục hợp tỉ lệ khung: chữ không bị cắt, phụ đề không đè chữ quan trọng.
6. Nhận diện kênh (nếu report.md có): logo góc không che chữ/tiêu đề của cảnh; ảnh INTRO.jpg/OUTRO.jpg có tên kênh,
   câu kêu gọi đúng như report.md, đúng dấu, không bị cắt. Sai câu kêu gọi hoặc logo che chữ là lỗi "nang"
   (ghi shot là "INTRO"/"OUTRO" hoặc cảnh bị che)."""

ANSWER = """Trả về DUY NHẤT một khối JSON:
{"issues": [{"shot": "S01", "severity": "nang|nhe", "note": "mô tả ngắn, cách sửa"}],
  "summary": "1–3 câu nhận xét chung"}
"nang" = phải sửa trước khi giao (sai nội dung, chữ sai/thiếu dấu, lộ thương hiệu, chữ bị cắt). "nhe" = góp ý thẩm mỹ."""


def _guide() -> str:
    sc = config.shotcraft_dir()
    guide = sc / "references" / "final-review.md" if sc else None
    return guide.read_text(encoding="utf-8") if guide and guide.exists() else "(không tìm thấy final-review.md)"


def review_images(job: Path, changed: set[str] | None) -> list[Path]:
    """Ảnh đưa cho người rà: rà toàn bộ → bảng gộp (ít ảnh); rà phần đổi → ảnh lẻ của các cảnh đổi."""
    if changed is None:
        return sheets(job) or images(job)
    return images(job, changed)


def build_prompt_incremental(job: Path, changed: set[str], prev: dict, attached: bool) -> str:
    """Vòng rà tiếp theo: chỉ xem các cảnh đã render lại; dữ liệu cảnh đưa thẳng vào prompt (không đọc lại cả file)."""
    sl = json.loads((job / "shotlist.json").read_text(encoding="utf-8"))
    sents = json.loads((job / "timing.json").read_text(encoding="utf-8"))["sentences"]
    rows = []
    for s in sl["shots"]:
        if s["id"] not in changed:
            continue
        lines = " ".join(x["text"] for x in sents if x["end"] > s["start"] and x["start"] < s["end"])
        rows.append(f"- {s['id']} ({s['start']:.1f}–{s['end']:.1f} s, thẻ {s['card'] or 'quay màn hình'}, "
                    f"chuyển cảnh {s['transition_in']}): lời đọc: «{lines}»")
    for n in sorted(changed & {"INTRO", "OUTRO"}):
        rows.append(f"- {n}: khung {n.lower()} của kênh (đối chiếu dòng 'Nhận diện kênh' trong {job / 'report.md'})")
    old = [i for i in prev.get("issues", []) if i.get("shot") in changed]
    old_txt = "\n".join(f"- {i.get('shot')} ({i.get('severity')}): {i.get('note', '')}" for i in old) or "- (không có)"
    imgs = review_images(job, changed)
    how = "Ảnh khung các cảnh này đã được đính kèm." if attached else \
        "Mở từng ảnh khung dưới đây (đọc file ảnh):\n" + "\n".join(f"- {p}" for p in imgs)
    return f"""Bạn là người rà soát ĐỘC LẬP một video dựng lại bằng motion graphics, lồng tiếng Việt.
Bạn không tham gia dựng video. Chỉ đọc, không sửa file.

Đây là vòng rà TIẾP THEO: chỉ các cảnh dưới đây đã được sửa và render lại. Các cảnh khác đã rà và giữ nguyên
kết quả cũ — KHÔNG cần xem.

Cảnh cần rà:
{chr(10).join(rows)}

Lỗi lần rà trước của các cảnh này (kiểm xem đã hết chưa, và có lỗi mới không):
{old_txt}

{how}
Ảnh `review/<cảnh>.jpg` là khung giữa của cảnh. Cần đối chiếu thêm thì đọc {job / 'report.md'} hoặc {job / 'script.vi.md'}.

Điểm bắt buộc:
{RULES}

--- HƯỚNG DẪN RÀ SOÁT SHOTCRAFT ---
{_guide()}
--- HẾT ---

Chỉ báo lỗi của các cảnh trong danh sách trên.
{ANSWER}
"""


def shot_rows(job: Path) -> str:
    """Mỗi cảnh một dòng: giờ, thẻ, chuyển cảnh, lời đọc — người rà khỏi phải mở shotlist/timing/script."""
    try:
        sl = json.loads((job / "shotlist.json").read_text(encoding="utf-8"))
        sents = json.loads((job / "timing.json").read_text(encoding="utf-8"))["sentences"]
    except (FileNotFoundError, KeyError):
        return "\n".join(f"- đọc {job / n}" for n in INPUTS if (job / n).exists())
    return "\n".join(
        f"- {s['id']} ({s['start']:.1f}–{s['end']:.1f} s, {s['card'] or 'quay màn hình'}, {s['transition_in']}): "
        + " ".join(x["text"] for x in sents if x["end"] > s["start"] + 0.05 and x["start"] < s["end"] - 0.05)
        for s in sl["shots"])


def build_prompt(job: Path, attached: bool) -> str:
    guide_txt = _guide()
    rows = shot_rows(job)
    shs = sheets(job)
    imgs = "\n".join(f"- {p}" for p in review_images(job, None))
    if shs:
        how = ("Các BẢNG GỘP ảnh khung đã được đính kèm" if attached else
               "Mở từng BẢNG GỘP ảnh khung dưới đây (đọc file ảnh):\n" + imgs) + \
              ("\nMỗi ô có nhãn vàng là tên cảnh (khung giữa cảnh); ô INTRO/OUTRO là intro/outro kênh. Cần soi chữ nhỏ "
               f"của cảnh nào thì mở ảnh lẻ {job / 'review'}/<cảnh>.jpg.")
    else:
        how = ("Các ảnh khung đã được đính kèm theo thứ tự tên cảnh." if attached else
               "Mở từng ảnh khung dưới đây để xem (đọc file ảnh):\n" + imgs) + \
              "\nMỗi ảnh `review/<cảnh>.jpg` là khung giữa của cảnh đó; INTRO.jpg/OUTRO.jpg (nếu có) là intro/outro kênh."
    return f"""Bạn là người rà soát ĐỘC LẬP một video dựng lại bằng motion graphics, lồng tiếng Việt.
Bạn không tham gia dựng video. Chỉ đọc, không sửa file.

Lời đọc của từng cảnh (đủ để đối chiếu, KHÔNG cần mở file nào khác ngoài ảnh; nhận diện kênh: {job / 'report.md'} nếu có ô INTRO/OUTRO):
{rows}

{how}

Làm trong tối đa 4 lượt: lượt 1 mở TẤT CẢ bảng gộp cùng một tin nhắn; lượt 2 (nếu cần) mở cùng lúc tối đa 4 ảnh lẻ nghi có lỗi;
rồi trả lời. Không mở lần lượt từng ảnh lẻ.

Chấm theo hướng dẫn rà soát của video-shotcraft (dưới đây), cộng thêm các điểm bắt buộc của bộ skill này:
{RULES}

--- HƯỚNG DẪN RÀ SOÁT SHOTCRAFT ---
{guide_txt}
--- HẾT ---

{ANSWER}
"""


def extract(raw: str) -> dict:
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.S)
    cands = [m.group(1)] if m else []
    depth, start = 0, None
    for i, ch in enumerate(raw):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}" and depth:
            depth -= 1
            if depth == 0 and start is not None:
                cands.append(raw[start:i + 1])
    for c in reversed(cands):
        try:
            obj = json.loads(c)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("issues"), list):
            return obj
    raise ValueError("Không tìm thấy JSON {issues: [...]} trong câu trả lời")




def write(job: Path, obj: dict, kind: str, changed: set[str] | None = None, prev: dict | None = None) -> int:
    """Ghi review.json + mục "Rà soát độc lập". Rà phần đổi → giữ lỗi cũ của các cảnh không đổi."""
    obj["reviewer"] = kind
    obj["round"] = int((prev or {}).get("round", 0)) + 1
    if changed is not None and prev is not None:
        kept = [i for i in prev.get("issues", []) if i.get("shot") not in changed]
        obj["issues"] = kept + obj["issues"]
        obj["reviewed"] = sorted(changed)
        obj["summary"] = f"Vòng {obj['round']} chỉ rà {len(changed)} đoạn đã đổi ({', '.join(sorted(changed)) or 'không có'}); " \
                         f"lỗi các cảnh khác giữ từ vòng trước. " + obj.get("summary", "").strip()
    else:
        obj["reviewed"] = "all"
    obj["segment_keys"] = seg_keys(job)
    (job / "review.json").write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    heavy = [i for i in obj["issues"] if i.get("severity") == "nang"]
    lines = [SECTION, "", f"Phiên rà: {kind} · vòng {obj['round']} · lỗi nặng: {len(heavy)} · góp ý: "
             f"{len(obj['issues']) - len(heavy)}", "", obj.get("summary", "").strip(), ""]
    lines += [f"- **{i.get('shot', '?')}** ({'NẶNG' if i.get('severity') == 'nang' else 'nhẹ'}): {i.get('note', '')}"
              for i in obj["issues"]]
    rep = job / "report.md"
    if rep.exists():
        txt = rep.read_text(encoding="utf-8")
        head = txt.split(SECTION)[0].rstrip() + "\n\n"
        rep.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 1 if heavy else 0


def plan(job: Path, full: bool) -> tuple[set[str] | None, dict | None]:
    """(changed, prev): changed=None → rà toàn bộ; tập rỗng → hình không đổi so với lần rà trước."""
    changed, prev = changed_since_review(job)
    if full:
        return None, prev
    return changed, prev


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", type=Path, required=True)
    ap.add_argument("--has-subagent", action="store_true")
    ap.add_argument("--print-prompt", action="store_true")
    ap.add_argument("--from-file", type=Path)
    ap.add_argument("--full", action="store_true", help="rà lại toàn bộ (mặc định: từ vòng 2 chỉ rà đoạn đã đổi)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    job = a.job.resolve()
    if not images(job):
        raise SystemExit("Chưa có JOB/review/*.jpg — chạy `vremake_cli.py report` trước.")
    changed, prev = plan(job, a.full)
    if changed is not None and not changed:
        # Render lại nhưng không đoạn hình nào đổi (vd. chỉ đổi tiếng) → giữ nguyên kết quả rà, ghi lại cho khớp final.mp4.
        obj = {"issues": [], "summary": "Không đoạn hình nào đổi so với lần rà trước."}
        print("Không đoạn hình nào đổi so với lần rà trước — giữ nguyên kết quả rà.")
        return write(job, obj, prev.get("reviewer", "?"), changed, prev)

    def prompt_for(attached: bool) -> str:
        return build_prompt(job, attached) if changed is None else build_prompt_incremental(job, changed, prev, attached)

    if a.print_prompt:
        print(prompt_for(False))
        return 0
    if a.from_file:
        return write(job, extract(a.from_file.read_text(encoding="utf-8")), "subagent", changed, prev)
    import os
    v = resolve_verifier(dict(os.environ), config.load(), a.has_subagent)
    if v.kind in ("none", "subagent"):
        print("Cần subagent: chạy --print-prompt, giao nguyên văn cho subagent mới, rồi --from-file." if v.kind == "subagent"
              else "Không có cách mở phiên mới (codex/claude). Cài một CLI agent hoặc dùng subagent.")
        return 2
    runs = [(v.kind, list(v.cmd))]
    cfg = config.load()
    if v.kind == "codex" and cfg.get("claude_cmd"):
        # Codex hết quota thường trả rỗng → tự chuyển sang claude (đọc ảnh bằng công cụ Read, không đính kèm).
        runs.append(("claude", claude_review_cmd(cfg["claude_cmd"])))
    elif v.kind == "claude":
        runs = [("claude", claude_review_cmd(cfg.get("claude_cmd") or v.cmd[:1]))]
    last = ""
    for kind, cmd in runs:
        attached = kind == "codex"
        if attached:  # codex exec -i ảnh... -  (prompt qua stdin)
            cmd = cmd[:-1] + [x for p in review_images(job, changed) for x in ("-i", str(p))] + ["-"]
        prompt = prompt_for(attached)
        for _ in range(2):
            try:
                r = subprocess.run(cmd, input=prompt.encode("utf-8"), capture_output=True, timeout=TIMEOUT, cwd=job)
            except (OSError, subprocess.TimeoutExpired) as e:
                last = f"{kind}: {e}"
                break
            last = r.stdout.decode("utf-8", "replace")
            if not last.strip():  # rỗng (hết quota, lỗi đăng nhập) → thử lối kế tiếp, không thử lại cùng lối
                last = f"{kind} trả rỗng; stderr: " + r.stderr.decode("utf-8", "replace")[-600:]
                break
            try:
                return write(job, extract(last), kind, changed, prev)
            except ValueError:
                continue
        if len(runs) > 1 and kind != runs[-1][0]:
            print(f"Phiên rà {kind} không dùng được — chuyển sang {runs[-1][0]}.")
    print("Phiên rà không trả JSON hợp lệ:\n" + last[-2000:])
    return 2


def claude_review_cmd(base: list[str]) -> list[str]:
    """claude -p chỉ được đọc (xem ảnh review/*.jpg), không sửa file."""
    return [*base, "-p", "--output-format", "text", "--allowedTools", "Read,Glob"]


if __name__ == "__main__":
    sys.exit(main())