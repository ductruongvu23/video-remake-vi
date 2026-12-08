"""Cổng kiểm ý: mở một phiên agent MỚI để so nội dung gốc với bản viết lại.

    python scripts/run_verifier.py --job JOB --round N [--has-subagent] [--print-prompt]
    python scripts/run_verifier.py --job JOB --round N --from-file RESULT.txt

- Thoát 0: PASS; 1: FAIL; 2: không có cách mở phiên mới (hoặc cần agent tự tạo subagent);
  3: LỖI HẠ TẦNG — phiên chấm không chạy được (mạng/chứng chỉ/đăng nhập/quá giờ), KHÔNG phải kết quả chấm;
  4: transcript.json bị sửa sau bước chép lời, hoặc asr_corrections.json sai dạng.
- --print-prompt: chỉ in prompt chấm, để agent đưa nguyên văn cho subagent sạch ngữ cảnh.
- --from-file: nạp câu trả lời của subagent (văn bản thô) và ghi JOB/fidelity.json.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vremake import config, schemas, state  # noqa: E402

PROMPT_FILE = Path(__file__).resolve().parents[1] / "prompts" / "verify_fidelity.md"
TIMEOUT = int(os.environ.get("VREMAKE_VERIFIER_TIMEOUT", "900"))


class InfraError(RuntimeError):
    """Phiên chấm không chạy được — khác với chấm ra FAIL."""


@dataclass
class Verifier:
    kind: str  # env | subagent | codex | claude | none
    cmd: list[str] | None


def resolve_verifier(env: dict, cfg: dict, agent_has_subagent: bool) -> Verifier:
    if env.get("VREMAKE_VERIFIER_CMD"):
        return Verifier("env", shlex.split(env["VREMAKE_VERIFIER_CMD"], posix=os.name != "nt"))
    if agent_has_subagent:
        return Verifier("subagent", None)
    if cfg.get("codex_cmd"):
        return Verifier("codex", [*cfg["codex_cmd"], "exec", "--skip-git-repo-check",
                                  "--sandbox", "read-only", "-"])
    if cfg.get("claude_cmd"):
        return Verifier("claude", [*cfg["claude_cmd"], "-p", "--output-format", "text"])
    return Verifier("none", None)


def load_corrections(job: Path) -> list[dict]:
    """JOB/asr_corrections.json: đính chính chỗ chép lời sai, mỗi mục phải có bằng chứng."""
    p = job / "asr_corrections.json"
    if not p.exists():
        return []
    data = json.loads(p.read_text(encoding="utf-8"))
    items = data.get("corrections") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise ValueError("asr_corrections.json phải có dạng {\"corrections\": [...]}")
    for i, c in enumerate(items):
        miss = [k for k in ("segment_id", "heard", "correct", "evidence") if not str(c.get(k, "")).strip()]
        if miss:
            raise ValueError(f"asr_corrections.json mục {i}: thiếu {', '.join(miss)}")
    return items


def transcript_tampered(job: Path) -> bool:
    """transcript.json khác bản bước chép lời đã ghi → bị sửa tay (phải dùng asr_corrections.json)."""
    rec = state.load(job)["steps"].get("transcribe")
    want = (rec or {}).get("outputs", {}).get("transcript.json")
    return bool(want) and state._hash(job / "transcript.json") != want


def build_prompt(job: Path) -> str:
    parts = [PROMPT_FILE.read_text(encoding="utf-8")]
    for name, lang in (("transcript.json", "json"), ("ideas.json", "json"), ("script.vi.md", "markdown")):
        parts.append(f"\n\n## {name}\n\n```{lang}\n{(job / name).read_text(encoding='utf-8')}\n```")
    corr = load_corrections(job)
    if corr:
        parts.append("\n\n## asr_corrections.json\n\n```json\n"
                     + json.dumps({"corrections": corr}, ensure_ascii=False, indent=2) + "\n```")
    return "".join(parts)


def extract_json(raw: str) -> dict:
    import re
    for m in re.finditer(r"```(?:json)?\s*\n(.*?)```", raw, re.S):
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    # Khối {...} cân ngoặc cuối cùng có thể parse được.
    starts = [i for i, c in enumerate(raw) if c == "{"]
    for s in starts:
        depth, in_str, esc = 0, False, False
        for j in range(s, len(raw)):
            c = raw[j]
            if in_str:
                esc = (c == "\\") and not esc
                if c == '"' and not esc:
                    in_str = False
                continue
            if c == '"':
                in_str = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    try:
                        obj = json.loads(raw[s:j + 1])
                        if isinstance(obj, dict) and "items" in obj:
                            return obj
                    except json.JSONDecodeError:
                        pass
                    break
    raise ValueError("không tìm thấy JSON hợp lệ trong câu trả lời của phiên chấm")


def is_pass(f: dict) -> bool:
    return (not f.get("missing_from_ideas") and not f.get("extra_content")
            and bool(f.get("items")) and all(i["status"] == "khop" for i in f["items"]))


def _fail(kind: str, rnd: int, why: str) -> dict:
    return {"verdict": "FAIL", "missing_from_ideas": [], "items": [], "extra_content": [f"invalid verifier output: {why}"],
            "verifier": kind, "round": rnd}


def _finalize(obj: dict, kind: str, rnd: int) -> dict:
    obj["verifier"], obj["round"] = kind, rnd
    obj.setdefault("missing_from_ideas", [])
    obj.setdefault("extra_content", [])
    schemas.validate({**obj, "verdict": "FAIL"}, "fidelity")
    obj["verdict"] = "PASS" if is_pass(obj) else "FAIL"  # không tin verdict tự khai
    return obj


def verify_with(runner: Callable[[str], str], prompt: str, kind: str, rnd: int) -> dict:
    last, answered = "", False
    for _ in range(2):
        try:
            raw = runner(prompt)
        except Exception as e:  # noqa: BLE001  (timeout, lỗi tiến trình)
            last = f"{type(e).__name__}: {e}"
            continue
        answered = True
        try:
            return _finalize(extract_json(raw), kind, rnd)
        except (ValueError, schemas.SchemaError) as e:
            last = str(e)
    if not answered:
        raise InfraError(last)
    return _fail(kind, rnd, last)


def _subprocess_runner(cmd: list[str], cwd: Path) -> Callable[[str], str]:
    def run(prompt: str) -> str:
        r = subprocess.run(cmd, input=prompt.encode("utf-8"), capture_output=True, timeout=TIMEOUT, cwd=cwd)
        out = r.stdout.decode("utf-8", "replace")
        if r.returncode != 0 and not out.strip():
            raise RuntimeError(r.stderr.decode("utf-8", "replace")[-500:])
        return out
    return run


def _write(job: Path, f: dict) -> None:
    schemas.dump(f, job / "fidelity.json", "fidelity")
    if f["verdict"] == "PASS":
        state.mark_done(job, "fidelity", [job / "transcript.json", job / "ideas.json", job / "script.vi.md"],
                        [job / "fidelity.json"])


def _report(f: dict) -> int:
    for i in f["items"]:
        if i["status"] != "khop":
            print(f"[{i['status']}] {i['idea_id']}: {i['note']}")
    for m in f["missing_from_ideas"]:
        print(f"[thiếu trong ideas.json] {m}")
    for x in f["extra_content"]:
        print(f"[nội dung thừa] {x}")
    print(f"{f['verdict']} (phiên chấm: {f['verifier']}, vòng {f['round']})")
    return 0 if f["verdict"] == "PASS" else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", type=Path, required=True)
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--has-subagent", action="store_true",
                    help="agent hiện tại tự tạo được subagent sạch ngữ cảnh")
    ap.add_argument("--print-prompt", action="store_true")
    ap.add_argument("--from-file", type=Path)
    a = ap.parse_args()
    job = a.job.resolve()
    if transcript_tampered(job):
        print("transcript.json đã bị sửa sau bước chép lời — cổng kiểm ý từ chối chấm. Khôi phục bản gốc "
              "(chạy lại transcribe) và ghi đính chính kèm bằng chứng vào JOB/asr_corrections.json.", file=sys.stderr)
        return 4
    try:
        prompt = build_prompt(job)
    except ValueError as e:
        print(f"Lỗi asr_corrections.json: {e}", file=sys.stderr)
        return 4
    if a.print_prompt:
        sys.stdout.reconfigure(encoding="utf-8")
        print(prompt)
        return 0
    if a.from_file:
        f = verify_with(lambda _p: a.from_file.read_text(encoding="utf-8"), prompt, "subagent", a.round)
        _write(job, f)
        return _report(f)
    v = resolve_verifier(dict(os.environ), config.load(), a.has_subagent)
    if v.kind == "subagent":
        print("Hãy tạo một subagent sạch ngữ cảnh, đưa nó nguyên văn đầu ra của "
              "`run_verifier.py --job JOB --print-prompt`, lưu câu trả lời vào file rồi chạy "
              "`run_verifier.py --job JOB --round N --from-file FILE`.")
        return 2
    if v.kind == "none":
        print("Không có cách mở phiên chấm mới (không có subagent, codex, claude hay VREMAKE_VERIFIER_CMD). "
              "Dừng lại và báo người dùng; KHÔNG tự chấm.", file=sys.stderr)
        return 2
    try:
        f = verify_with(_subprocess_runner(v.cmd, job), prompt, v.kind, a.round)
    except InfraError as e:
        print(f"LỖI HẠ TẦNG: phiên chấm ({v.kind}) không chạy được — đây KHÔNG phải kết quả chấm.\n{str(e)[-800:]}\n"
              "Kiểm tra: lệnh agent chạy được ngoài job không (đăng nhập, mạng, chứng chỉ), rồi chạy lại. "
              "Có thể chọn lệnh khác qua biến VREMAKE_VERIFIER_CMD hoặc dùng subagent (--has-subagent).", file=sys.stderr)
        return 3
    _write(job, f)
    return _report(f)


if __name__ == "__main__":
    sys.exit(main())
