"""Điều phối job video-remake-vi.

    vremake_cli.py init VIDEO [--aspect 9:16|16:9|1:1] [--voice "Hải Đăng"] [--tempo 1.12] [--bgm PATH] [--jobs-dir DIR]
    vremake_cli.py status --job JOB        # bước tiếp theo + skill con + lệnh
    vremake_cli.py done --job JOB --step ideas|rewrite|shotlist   # kiểm & đánh dấu bước agent tự làm
    vremake_cli.py report --job JOB        # sau render: report.md + khung rà soát, đánh dấu render xong
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_fidelity_static import parse_script  # noqa: E402
from new_project import ascii_name  # noqa: E402
from vremake import config, schemas, state  # noqa: E402

ASPECTS = ["9:16", "16:9", "1:1"]
ROOT = config.PACKAGE_DIR

SKILL_OF = {
    "transcribe": "skills/transcribe/SKILL.md",
    "ideas": "skills/faithful-rewrite/SKILL.md (Bước 1)",
    "rewrite": "skills/faithful-rewrite/SKILL.md (Bước 2–3)",
    "fidelity": "skills/faithful-rewrite/SKILL.md (Bước 3–4)",
    "narrate": "skills/narrate/SKILL.md",
    "shotlist": "skills/compose/SKILL.md (mục 1–6)",
    "render": "skills/compose/SKILL.md (mục 7)",
}


def _py() -> str:
    return sys.executable


def _job(job: Path) -> dict:
    p = job / "job.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def cmd_init(a) -> int:
    from narrate import validate_tempo
    try:
        tempo = validate_tempo(a.tempo)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    video = Path(a.video).resolve()
    if not video.exists():
        print(f"Không thấy video: {video}", file=sys.stderr)
        return 2
    job = Path(a.jobs_dir).resolve() / Path(ascii_name(video.name)).stem
    job.mkdir(parents=True, exist_ok=True)
    data = {"video": str(video), "aspect": a.aspect, "voice": a.voice, "tempo": tempo,
            "bgm": str(Path(a.bgm).resolve()) if a.bgm else None}
    (job / "job.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"JOB={job}")
    return 0


def _command(step: str, job: Path, jd: dict) -> str:
    py, r, j = f'"{_py()}"', ROOT, f'"{job}"'
    return {
        "transcribe": f'{py} "{r / "scripts/transcribe.py"}" "{jd.get("video", "VIDEO")}" --job {j}',
        "ideas": f"(agent) viết {job / 'ideas.json'} rồi: {py} \"{r / 'scripts/vremake_cli.py'}\" done --job {j} --step ideas",
        "rewrite": f"(agent) viết {job / 'script.vi.md'} rồi: {py} \"{r / 'scripts/vremake_cli.py'}\" done --job {j} --step rewrite",
        "fidelity": f'{py} "{r / "scripts/check_fidelity_static.py"}" --job {j}  →  {py} "{r / "scripts/run_verifier.py"}" --job {j} --round N',
        "narrate": f'{py} "{r / "scripts/narrate.py"}" --job {j} --voice "{jd.get("voice", "Hải Đăng")}" --tempo {jd.get("tempo", 1.12)}',
        "shotlist": f"(agent) dựng cảnh theo skill compose; aspect={jd.get('aspect', '9:16')}",
        "render": f'node "{r / "scripts/render.mjs"}" --job {j}  →  {py} "{r / "scripts/vremake_cli.py"}" report --job {j}',
    }[step]


def _mark(ok: bool | None) -> str:
    return {True: "[x]", False: "[ ]", None: "[?]"}[ok]


def compose_progress(job: Path) -> list[str]:
    """Việc nào của bước shotlist (compose mục 1–6) đã xong — để làm tiếp job dở mà không phải dò file."""
    shots_dir = job / "remotion" / "src" / "shots"
    sl_p, chk_p = job / "shotlist.json", job / "shots_check.json"
    rows: list[str] = []
    rows.append(f"{_mark((job / 'design.md').exists())} 1. design.md (bảng màu, font)")
    sl = None
    if sl_p.exists():
        try:
            sl = schemas.load(sl_p, "shotlist")
        except schemas.SchemaError as e:
            rows.append(f"[ ] 2. shotlist.json sai schema: {str(e)[:120]}")
    if sl is not None:
        rows.append(f"[x] 2. shotlist.json: {len(sl['shots'])} cảnh")
        chk_ok = None
        if chk_p.exists():
            c = json.loads(chk_p.read_text(encoding="utf-8"))
            chk_ok = bool(c.get("ok")) and chk_p.stat().st_mtime >= sl_p.stat().st_mtime
        rows.append(f"{_mark(bool(chk_ok))} 4. check_shots.py ĐẠT"
                    + ("" if chk_ok else " (chưa chạy / chưa đạt / shotlist sửa sau lần kiểm → chạy lại)"))
    elif not sl_p.exists():
        rows.append("[ ] 2. shotlist.json chưa có")
    has_proj = (job / "remotion" / "package.json").exists()
    rows.append(f"{_mark(has_proj)} 5. dự án Remotion (new_project.py)")
    if has_proj and sl is not None:
        need = [s["id"] for s in sl["shots"] if s["kind"] == "card"]
        missing = [i for i in need if not (shots_dir / f"{i}.tsx").exists()]
        rows.append(f"{_mark(not missing)} 5. import_card.py: {len(need) - len(missing)}/{len(need)} cảnh card đã có"
                    + (f" — thiếu {', '.join(missing[:12])}{'…' if len(missing) > 12 else ''}" if missing else ""))
        try:
            from check_shots import check_imported_styles
            mism = check_imported_styles(job, sl)
        except Exception:  # noqa: BLE001 — chỉ là gợi ý tiến độ
            mism = []
        if mism:
            rows.append(f"[ ] 5. style lệch component: {', '.join(i.shot_id for i in mism)} (check_shots.py báo chi tiết)")
        if shots_dir.exists():
            from lint_cards import lint
            left = lint(job)
            rows.append(f"{_mark(not left)} 5. lint_cards.py: " + ("sạch" if not left else f"còn {len(left)} chỗ chữ/số sót"))
    stills = sorted((job / "stills").glob("*.png")) if (job / "stills").exists() else []
    rows.append(f"{_mark(bool(stills))} 6. ảnh tĩnh tự kiểm: {len(stills)} ảnh trong stills/ (phải XEM từng ảnh)")
    rows.append("[ ] 7. vremake_cli.py done --step shotlist (chặn nếu check_shots/lint chưa đạt)")
    return rows


def review_state(job: Path) -> tuple[str, str]:
    """('missing'|'heavy'|'ok', mô tả) cho bước rà soát độc lập sau render."""
    p = job / "review.json"
    if not p.exists():
        return "missing", "chưa rà soát độc lập (review.json chưa có; report.md mục 'Rà soát độc lập' còn trống)"
    r = json.loads(p.read_text(encoding="utf-8"))
    if (job / "final.mp4").stat().st_mtime > p.stat().st_mtime:
        return "missing", "final.mp4 render lại sau lần rà → phải chạy report + rà lại"
    heavy = [i for i in r.get("issues", []) if i.get("severity") == "nang"]
    if heavy:
        return "heavy", f"rà soát còn {len(heavy)} lỗi nặng: " + "; ".join(f"{i.get('shot')}: {i.get('note', '')[:60]}"
                                                                      for i in heavy[:5])
    return "ok", f"rà soát độc lập: không lỗi nặng ({r.get('reviewer', '?')})"


def cmd_status(a) -> int:
    job = Path(a.job).resolve()
    jd = _job(job)
    step = state.next_step(job)
    py, j = f'"{_py()}"', f'"{job}"'
    if step is None:
        st, msg = review_state(job)
        if st == "ok":
            print(f"XONG: {job / 'final.mp4'} — báo cáo ở {job / 'report.md'}\n{msg}")
            return 0
        print(f"BƯỚC TIẾP: review\nSKILL: {(ROOT / 'skills/compose/SKILL.md').as_posix()} (mục 7)\n{msg}")
        if st == "heavy":
            print("LỆNH: sửa cảnh → node render.mjs --job JOB → vremake_cli.py report → run_review.py (tối đa 3 vòng)")
        else:
            print(f'LỆNH: {py} "{ROOT / "scripts/run_review.py"}" --job {j} [--has-subagent]'
                  f'  (subagent: --print-prompt → giao nguyên văn → --from-file FILE)')
        return 0
    skill_rel, _, note = SKILL_OF[step].partition(" ")
    print(f"BƯỚC TIẾP: {step}\nSKILL: {(ROOT / skill_rel).as_posix()} {note}".rstrip())
    print(f"LỆNH: {_command(step, job, jd)}")
    if step == "shotlist":
        print("TIẾN ĐỘ (làm tiếp từ mục đầu tiên chưa [x]):")
        for r in compose_progress(job):
            print("  " + r)
    elif step == "render":
        fin = job / "final.mp4"
        print(f"TIẾN ĐỘ:\n  {_mark(fin.exists())} final.mp4\n  {_mark((job / 'report.md').exists())} report.md"
              f"\n  [ ] run_review.py (rà soát độc lập)")
    return 0


def cmd_done(a) -> int:
    job = Path(a.job).resolve()
    try:
        if a.step == "ideas":
            schemas.load(job / "ideas.json", "ideas")
            state.mark_done(job, "ideas", [job / "transcript.json"], [job / "ideas.json"])
        elif a.step == "rewrite":
            sents = parse_script((job / "script.vi.md").read_text(encoding="utf-8"))
            bad = [s for s in sents if not s.idea_id]
            if not sents or bad:
                raise ValueError(f"script.vi.md có dòng thiếu mã ý [Ixx]: {bad[0].text[:60] if bad else '(rỗng)'}")
            state.mark_done(job, "rewrite", [job / "ideas.json"], [job / "script.vi.md"])
        elif a.step == "shotlist":
            schemas.load(job / "shotlist.json", "shotlist")
            chk = job / "shots_check.json"
            if not chk.exists() or not json.loads(chk.read_text(encoding="utf-8"))["ok"] \
                    or chk.stat().st_mtime < (job / "shotlist.json").stat().st_mtime:
                raise ValueError("check_shots.py chưa đạt hoặc chưa chạy lại sau khi sửa shotlist.json")
            jd = _job(job)
            sl = json.loads((job / "shotlist.json").read_text(encoding="utf-8"))
            if jd.get("aspect") and sl["aspect"] != jd["aspect"]:
                raise ValueError(f"shotlist.aspect={sl['aspect']} khác tỉ lệ đã chọn {jd['aspect']}")
            if (job / "remotion" / "src" / "shots").exists():
                from lint_cards import lint
                left = lint(job)
                if left:
                    raise ValueError(f"lint_cards.py còn {len(left)} chỗ chữ/số/thương hiệu sót trong bản sao demo — "
                                     f"chạy lint_cards.py --job để xem; sửa, hoặc đánh dấu hợp lệ bằng lint_allow.txt / "
                                     f"`// lint-ok: lý do`")
            state.mark_done(job, "shotlist", [job / "timing.json"], [job / "shotlist.json"])
        else:
            raise ValueError(f"bước không đánh dấu tay được: {a.step}")
    except (ValueError, FileNotFoundError, schemas.SchemaError) as e:
        print(f"CHƯA ĐẠT: {e}", file=sys.stderr)
        return 2
    print(f"OK đánh dấu xong bước {a.step}")
    return 0


def _probe(ff: str, path: Path) -> dict:
    r = subprocess.run([ff, "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True)
    txt = r.stderr.decode("utf-8", "replace")
    out = {}
    if m := re.search(r"Duration: (\d+):(\d+):([\d.]+)", txt):
        out["duration"] = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    if m := re.search(r"Video: (\w+).*?, (\d{3,5})x(\d{3,5}).*?([\d.]+) fps", txt):
        out["video"] = f"{m[1]} {m[2]}×{m[3]} {m[4]} fps"
    if m := re.search(r"Audio: (\w+).*?(\d+) Hz, (\w+)", txt):
        out["audio"] = f"{m[1]} {m[2]} Hz {m[3]}"
    tail = txt[txt.rfind("Summary"):] if "Summary" in txt else ""
    if m := re.search(r"I:\s+(-?[\d.]+) LUFS", tail):
        out["lufs"] = float(m[1])
    if m := re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail):
        out["peak"] = float(m[1])
    return out


def cmd_report(a) -> int:
    job = Path(a.job).resolve()
    final = job / "final.mp4"
    if not final.exists():
        print("Chưa có final.mp4 — chạy render.mjs trước.", file=sys.stderr)
        return 2
    ff = config.ffmpeg()
    jd = _job(job)
    tr = json.loads((job / "transcript.json").read_text(encoding="utf-8"))
    ideas = json.loads((job / "ideas.json").read_text(encoding="utf-8"))["ideas"]
    fid = json.loads((job / "fidelity.json").read_text(encoding="utf-8"))
    timing = json.loads((job / "timing.json").read_text(encoding="utf-8"))
    sl = json.loads((job / "shotlist.json").read_text(encoding="utf-8"))
    chk = json.loads((job / "shots_check.json").read_text(encoding="utf-8"))
    info = _probe(ff, final)
    rev = job / "review"
    rev.mkdir(exist_ok=True)
    for s in sl["shots"]:
        mid = (s["start"] + s["end"]) / 2
        subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{mid:.3f}", "-i", str(final),
                        "-frames:v", "1", str(rev / f"{s['id']}.jpg")], capture_output=True)
    rows = "\n".join(f"| {s['id']} | {s['start']:.2f}–{s['end']:.2f} | {', '.join(s['idea_ids'])} | "
                     f"{s['card'] or 'quay màn hình'} | {s['style_key'] or s.get('clip') or ''} | {s['transition_in']} |"
                     for s in sl["shots"])
    md = f"""# Báo cáo: {Path(jd.get('video', '')).name}

| Hạng mục | Kết quả |
|---|---|
| Ngôn ngữ gốc | {tr['language']} · {tr['duration']:.1f} s · {len(tr['segments'])} đoạn ({sum(1 for x in tr['segments'] if x['flags'])} đoạn cần chú ý) |
| Số ý | {len(ideas)} |
| Cổng kiểm ý | {fid['verdict']} ở vòng {fid['round']} (phiên chấm: {fid['verifier']}) |
| Giọng đọc | VieNeu-TTS V3 Turbo · {timing['voice']} · atempo {timing['tempo']} · {len(timing['sentences'])} câu |
| Không lặp animation | {'ĐẠT' if chk['ok'] else 'KHÔNG ĐẠT'} · {sum(1 for s in sl['shots'] if s['kind'] == 'card')} thẻ khác nhau · {len(sl['shots'])} cảnh |
| Tỉ lệ khung | {sl['aspect']} |
| Video | {info.get('video', '?')} · {info.get('duration', 0):.2f} s |
| Âm thanh | {info.get('audio', '?')} · {info.get('lufs', '?')} LUFS · đỉnh {info.get('peak', '?')} dBFS |
| Bản không nhạc | {'final-nobgm.mp4' if (job / 'final-nobgm.mp4').exists() else 'không có BGM'} |

## Cảnh

| Cảnh | Thời gian (s) | Ý | Thẻ | Style / clip | Chuyển cảnh |
|---|---|---|---|---|---|
{rows}

Khung giữa mỗi cảnh: `review/<cảnh>.jpg`.

## Rà soát độc lập

(chưa có — điền sau khi subagent rà theo final-review.md)
"""
    (job / "report.md").write_text(md, encoding="utf-8")
    state.mark_done(job, "render", [job / "shotlist.json", job / "narration.wav"], [final, job / "report.md"])
    print(f"OK {job / 'report.md'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(prog="vremake_cli")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("video")
    p.add_argument("--aspect", choices=ASPECTS, default="9:16")
    p.add_argument("--voice", default="Hải Đăng"); p.add_argument("--tempo", type=float, default=1.12)
    p.add_argument("--bgm"); p.add_argument("--jobs-dir", default="job")
    p = sub.add_parser("status"); p.add_argument("--job", required=True)
    p = sub.add_parser("done"); p.add_argument("--job", required=True)
    p.add_argument("--step", required=True, choices=["ideas", "rewrite", "shotlist"])
    p = sub.add_parser("report"); p.add_argument("--job", required=True)
    a = ap.parse_args(argv)
    return {"init": cmd_init, "status": cmd_status, "done": cmd_done, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
