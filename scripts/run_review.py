"""Rà soát độc lập bản dựng: mở một phiên agent MỚI xem khung từng cảnh + báo cáo, chấm theo final-review của shotcraft.

    python scripts/run_review.py --job JOB [--has-subagent] [--print-prompt]
    python scripts/run_review.py --job JOB --from-file RESULT.txt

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


def images(job: Path) -> list[Path]:
    return sorted((job / "review").glob("*.jpg"))


def build_prompt(job: Path, attached: bool) -> str:
    sc = config.shotcraft_dir()
    guide = sc / "references" / "final-review.md" if sc else None
    guide_txt = guide.read_text(encoding="utf-8") if guide and guide.exists() else "(không tìm thấy final-review.md)"
    files = "\n".join(f"- {job / n}" for n in INPUTS if (job / n).exists())
    imgs = "\n".join(f"- {p}" for p in images(job))
    how = "Các ảnh khung đã được đính kèm theo thứ tự tên cảnh." if attached else \
        "Mở từng ảnh khung dưới đây để xem (đọc file ảnh):\n" + imgs
    return f"""Bạn là người rà soát ĐỘC LẬP một video dựng lại bằng motion graphics, lồng tiếng Việt.
Bạn không tham gia dựng video. Chỉ đọc, không sửa file.

Đọc các file sau (chỉ đọc):
{files}

{how}
Mỗi ảnh `review/<cảnh>.jpg` là khung giữa của cảnh đó (tên cảnh khớp shotlist.json); INTRO.jpg/OUTRO.jpg (nếu có)
là khung của intro/outro kênh.

Chấm theo hướng dẫn rà soát của video-shotcraft (dưới đây), cộng thêm các điểm bắt buộc của bộ skill này:
1. Chữ trên hình là tiếng Việt đúng dấu, không còn chữ Anh/Trung thừa từ demo mẫu (tên riêng, tên engine, lệnh được phép).
2. Không còn logo/tên thương hiệu của thư viện mẫu (video-shotcraft, Shotcraft...). Logo/tên KÊNH của người dùng
   (dòng "Nhận diện kênh" trong report.md) là được phép.
3. Nội dung hình khớp ý của câu thoại cùng thời điểm (script.vi.md + timing.json), không thêm thông tin sai.
   Đọc TỪNG nhãn chữ trên hình: phân nhóm, sơ đồ, mũi tên, thứ tự phải đúng quan hệ trong lời (ví dụ tên engine
   không được xếp dưới nhánh "công việc"). Sai quan hệ/phân nhóm là lỗi "nang".
4. Không cảnh nào trùng thẻ animation; hai cảnh liền nhau không cùng chuyển cảnh (xem report.md).
5. Bố cục hợp tỉ lệ khung: chữ không bị cắt, phụ đề không đè chữ quan trọng.
6. Nhận diện kênh (nếu report.md có): logo góc không che chữ/tiêu đề của cảnh; ảnh INTRO.jpg/OUTRO.jpg có tên kênh,
   câu kêu gọi đúng như report.md, đúng dấu, không bị cắt. Sai câu kêu gọi hoặc logo che chữ là lỗi "nang"
   (ghi shot là "INTRO"/"OUTRO" hoặc cảnh bị che).

--- HƯỚNG DẪN RÀ SOÁT SHOTCRAFT ---
{guide_txt}
--- HẾT ---

Trả về DUY NHẤT một khối JSON:
{{"issues": [{{"shot": "S01", "severity": "nang|nhe", "note": "mô tả ngắn, cách sửa"}}],
  "summary": "1–3 câu nhận xét chung"}}
"nang" = phải sửa trước khi giao (sai nội dung, chữ sai/thiếu dấu, lộ thương hiệu, chữ bị cắt). "nhe" = góp ý thẩm mỹ.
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


def write(job: Path, obj: dict, kind: str) -> int:
    obj["reviewer"] = kind
    (job / "review.json").write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    heavy = [i for i in obj["issues"] if i.get("severity") == "nang"]
    lines = [SECTION, "", f"Phiên rà: {kind} · lỗi nặng: {len(heavy)} · góp ý: {len(obj['issues']) - len(heavy)}", "",
             obj.get("summary", "").strip(), ""]
    lines += [f"- **{i.get('shot', '?')}** ({'NẶNG' if i.get('severity') == 'nang' else 'nhẹ'}): {i.get('note', '')}"
              for i in obj["issues"]]
    rep = job / "report.md"
    if rep.exists():
        txt = rep.read_text(encoding="utf-8")
        head = txt.split(SECTION)[0].rstrip() + "\n\n"
        rep.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 1 if heavy else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", type=Path, required=True)
    ap.add_argument("--has-subagent", action="store_true")
    ap.add_argument("--print-prompt", action="store_true")
    ap.add_argument("--from-file", type=Path)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    job = a.job.resolve()
    if not images(job):
        raise SystemExit("Chưa có JOB/review/*.jpg — chạy `vremake_cli.py report` trước.")
    if a.print_prompt:
        print(build_prompt(job, attached=False))
        return 0
    if a.from_file:
        return write(job, extract(a.from_file.read_text(encoding="utf-8")), "subagent")
    import os
    v = resolve_verifier(dict(os.environ), config.load(), a.has_subagent)
    if v.kind in ("none", "subagent"):
        print("Cần subagent: chạy --print-prompt, giao nguyên văn cho subagent mới, rồi --from-file." if v.kind == "subagent"
              else "Không có cách mở phiên mới (codex/claude). Cài một CLI agent hoặc dùng subagent.")
        return 2
    cmd = list(v.cmd)
    attached = v.kind == "codex"
    if attached:  # codex exec -i ảnh... -  (prompt qua stdin)
        cmd = cmd[:-1] + [x for p in images(job) for x in ("-i", str(p))] + ["-"]
    prompt = build_prompt(job, attached)
    last = ""
    for _ in range(2):
        r = subprocess.run(cmd, input=prompt.encode("utf-8"), capture_output=True, timeout=TIMEOUT, cwd=job)
        last = r.stdout.decode("utf-8", "replace")
        try:
            return write(job, extract(last), v.kind)
        except ValueError:
            continue
    print("Phiên rà không trả JSON hợp lệ:\n" + last[-2000:])
    return 2


if __name__ == "__main__":
    sys.exit(main())
