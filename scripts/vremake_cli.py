"""Điều phối job video-remake-vi.

    vremake_cli.py init VIDEO [--aspect 9:16|16:9|1:1] [--voice "Hải Đăng"] [--tempo 1.12] [--bgm PATH] [--jobs-dir DIR]
                              [--channel TÊN] [--logo ẢNH --logo-pos top-right --logo-size 0.12]
                              [--intro GIÂY --intro-title CHỮ --no-intro-sound] [--outro GIÂY --outro-text CHỮ --no-outro-voice]
                              [--no-branding]
    vremake_cli.py brief --job JOB [các tuỳ chọn logo/intro/outro như trên | --none]   # ghi/sửa yêu cầu kênh
    vremake_cli.py status --job JOB        # bước tiếp theo + skill con + lệnh
    vremake_cli.py done --job JOB --step ideas|rewrite|shotlist   # kiểm & đánh dấu bước agent tự làm
    vremake_cli.py report --job JOB        # sau render: report.md + khung rà soát, đánh dấu render xong
    vremake_cli.py clean --job JOB [--deliver DIR] [--deep] [--dry-run]   # video đã chốt: dọn file trung gian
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
from vremake import branding, config, schemas, state  # noqa: E402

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
    if a.no_branding or _branding_given(a):
        try:
            data["branding"] = _branding_from_args(a)
        except branding.BrandingError as e:
            print(str(e), file=sys.stderr)
            return 2
    (job / "job.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"JOB={job}")
    print(f"YÊU CẦU KÊNH: {branding.summary(branding.of_job(data))}")
    return 0


def _branding_given(a) -> bool:
    return any(getattr(a, k, None) for k in ("channel", "logo", "intro", "outro"))


def _branding_from_args(a) -> dict:
    if getattr(a, "no_branding", False) or getattr(a, "none", False):
        return branding.build()
    return branding.build(channel=a.channel, logo=a.logo, logo_pos=a.logo_pos, logo_size=a.logo_size,
                          logo_opacity=a.logo_opacity, intro=a.intro, intro_title=a.intro_title,
                          intro_sound=not getattr(a, "no_intro_sound", False),
                          outro=a.outro, outro_text=a.outro_text, outro_voice=not a.no_outro_voice)


BRIEF_QUESTIONS = """Hỏi người dùng MỘT LẦN, gộp trong một tin nhắn (bỏ câu họ đã trả lời trong yêu cầu):
  1. Tên kênh (hiện ở intro/outro)?
  2. Chèn logo không? → đường dẫn ảnh (PNG nền trong suốt là đẹp nhất), góc: trên-phải (mặc định) / trên-trái /
     dưới-phải / dưới-trái, cỡ (mặc định 12% chiều ngang). Logo hiện suốt phần nội dung.
  3. Intro đầu video không? → mấy giây (1–6, gợi ý 2–3), tiêu đề hiện ở intro (mặc định: tên kênh).
  4. Outro cuối video kêu gọi theo dõi không? → mấy giây (2–10, gợi ý 4–5), câu kêu gọi (vd. "Theo dõi kênh … để
     xem thêm"), có đọc thành tiếng không (mặc định có, cùng giọng đọc).
  5. (nếu chưa nói) tỉ lệ khung, nhạc nền.
Người dùng không muốn gì → ghi `--none`. Không tự bịa tên kênh, câu kêu gọi hay logo."""


def cmd_brief(a) -> int:
    job = Path(a.job).resolve()
    p = job / "job.json"
    if not p.exists():
        print(f"Chưa có job: {p} — chạy init trước.", file=sys.stderr)
        return 2
    jd = json.loads(p.read_text(encoding="utf-8"))
    if not (a.none or _branding_given(a)):
        print(f"YÊU CẦU KÊNH hiện tại: {branding.summary(branding.of_job(jd))}\n\n{BRIEF_QUESTIONS}")
        return 0
    try:
        new = _branding_from_args(a)
    except branding.BrandingError as e:
        print(str(e), file=sys.stderr)
        return 2
    old = jd.get("branding") or {}
    jd["branding"] = new
    p.write_text(json.dumps(jd, ensure_ascii=False, indent=2), encoding="utf-8")
    if (old.get("outro") or {}) != (new.get("outro") or {}):
        (job / "outro.wav").unlink(missing_ok=True)  # câu kêu gọi đổi → đọc lại
    print(f"OK yêu cầu kênh: {branding.summary(new)}")
    if (job / "remotion" / "public" / "props.json").exists():
        print("Dự án Remotion đã có → chạy lại new_project.py rồi render lại để áp dụng.")
    return 0


def _command(step: str, job: Path, jd: dict) -> str:
    py, r, j = f'"{_py()}"', ROOT, f'"{job}"'
    return {
        "transcribe": f'{py} "{r / "scripts/transcribe.py"}" "{jd.get("video", "VIDEO")}" --job {j}',
        "ideas": f"(agent) viết {job / 'ideas.json'} rồi: {py} \"{r / 'scripts/vremake_cli.py'}\" done --job {j} --step ideas",
        "rewrite": f"(agent) viết {job / 'script.vi.md'} rồi: {py} \"{r / 'scripts/vremake_cli.py'}\" done --job {j} --step rewrite",
        "fidelity": f'{py} "{r / "scripts/check_fidelity_static.py"}" --job {j}  →  {py} "{r / "scripts/run_verifier.py"}" --job {j} --round N',
        "narrate": f'{py} "{r / "scripts/narrate.py"}" --job {j} --voice "{jd.get("voice", "Hải Đăng")}" --tempo {jd.get("tempo", 1.12)}',
        "shotlist": f"(agent) dựng cảnh theo skill compose (lối nhanh), aspect={jd.get('aspect', '9:16')}: "
                    f'{py} "{r / "scripts/plan_shots.py"}" --job {j} --brief  →  viết design.md, theme.json, plan.txt  →  --build',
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
        rows.append(f"{_mark(not missing)} 5. cảnh đã viết: {len(need) - len(missing)}/{len(need)} cảnh card đã có"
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
            print("LỆNH: sửa đúng cảnh bị báo → node render.mjs --job JOB (chỉ render lại đoạn đổi) → vremake_cli.py report"
                  " → run_review.py (chỉ rà đoạn đổi; tối đa 3 vòng)")
        else:
            print(f'LỆNH: {py} "{ROOT / "scripts/run_review.py"}" --job {j} [--has-subagent]'
                  f'  (subagent: --print-prompt → giao nguyên văn → --from-file FILE)')
        return 0
    br = branding.of_job(jd)
    if br is None:
        print(f"BƯỚC TIẾP: brief (hỏi yêu cầu logo / intro / outro)\nSKILL: {(ROOT / 'SKILL.md').as_posix()} (mục 1)")
        print(BRIEF_QUESTIONS)
        print(f'LỆNH: {py} "{ROOT / "scripts/vremake_cli.py"}" brief --job {j} [--channel TÊN] [--logo ẢNH '
              f'--logo-pos top-right] [--intro 2.5 --intro-title CHỮ] [--outro 5 --outro-text CHỮ] | --none')
        return 0
    ot = br.get("outro")
    if step in ("shotlist", "render") and ot and ot.get("voice") and not (job / "outro.wav").exists():
        print(f"BƯỚC TIẾP: outro-voice (đọc câu kêu gọi cuối video)\nSKILL: {(ROOT / 'skills/narrate/SKILL.md').as_posix()}")
        print(f'LỆNH: {py} "{ROOT / "scripts/narrate.py"}" --job {j} --outro-only --voice "{jd.get("voice", "Hải Đăng")}"'
              f' --tempo {jd.get("tempo", 1.12)}')
        return 0
    skill_rel, _, note = SKILL_OF[step].partition(" ")
    print(f"BƯỚC TIẾP: {step}\nSKILL: {(ROOT / skill_rel).as_posix()} {note}".rstrip())
    print(f"LỆNH: {_command(step, job, jd)}")
    print(f"YÊU CẦU KÊNH: {branding.summary(br)}")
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
    br = branding.of_job(jd)
    off = branding.intro_seconds(br)
    rev = job / "review"
    rev.mkdir(exist_ok=True)
    for old in rev.glob("*.jpg"):
        old.unlink()

    def grab(t: float, name: str) -> None:
        subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(final),
                        "-frames:v", "1", str(rev / f"{name}.jpg")], capture_output=True)

    for s in sl["shots"]:
        grab(off + (s["start"] + s["end"]) / 2, s["id"])  # thời gian cảnh tính từ đầu phần nội dung
    if off:
        grab(off * 0.7, "INTRO")
    if branding.outro_seconds(br):
        grab(info.get("duration", 0) - branding.outro_seconds(br) * 0.3, "OUTRO")
    # Bảng gộp (6 ô một tấm) cho người rà xem một lần — ít ảnh, ít token hơn mở từng ảnh.
    from contact_sheet import make_sheets
    order = (["INTRO"] if off else []) + [s["id"] for s in sl["shots"]] + (["OUTRO"] if branding.outro_seconds(br) else [])
    n_sheets = len(make_sheets([(rev / f"{n}.jpg", n) for n in order], rev / "sheets" / "sheet", sl["aspect"], dense=True))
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
| Nhận diện kênh | {branding.summary(br)} |

## Cảnh

| Cảnh | Thời gian (s) | Ý | Thẻ | Style / clip | Chuyển cảnh |
|---|---|---|---|---|---|
{rows}

Khung giữa mỗi cảnh: `review/<cảnh>.jpg` (thời gian cảnh tính từ đầu phần nội dung{f'; intro lùi mọi cảnh {off} s' if off else ''}).
{'Intro: `review/INTRO.jpg`. ' if off else ''}{'Outro: `review/OUTRO.jpg`.' if branding.outro_seconds(br) else ''}
Bảng gộp: `review/sheets/sheet-1…{n_sheets}.jpg` (6 cảnh một tấm).

## Rà soát độc lập

(chưa có — điền sau khi subagent rà theo final-review.md)
"""
    (job / "report.md").write_text(md, encoding="utf-8")
    state.mark_done(job, "render", [job / "shotlist.json", job / "narration.wav"], [final, job / "report.md"])
    print(f"OK {job / 'report.md'}")
    return 0


def _size(p: Path) -> int:
    if p.is_file():
        return p.stat().st_size
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.is_dir() else 0


def clean_job(job: Path, deliver: Path | None = None, deep: bool = False, dry: bool = False) -> tuple[int, list[str]]:
    """Xoá file trung gian sau khi video đã chốt. Giữ kịch bản, lời đọc, mã cảnh, shotlist, review.json để còn sửa lại.

    Luôn xoá: segments/ (đoạn render dùng lại), stills/ và review/ (ảnh kiểm), log render, ảnh bằng chứng tên riêng,
    bundle Remotion còn sót trong thư mục tạm. --deliver DIR: chép final*.mp4 ra DIR rồi xoá bản trong job.
    --deep: xoá thêm source.* và audio.wav (tách lại được từ video gốc)."""
    import shutil
    import tempfile
    targets: list[Path] = [job / "segments", job / "stills", job / "review", job / "packs"]
    targets += [p for pat in ("render*.log", "render-out*.txt", "batch-*.log", "evidence-*.png", "evidence-sheet.jpg",
                              "ev_*.png") for p in job.glob(pat)]
    if deep:
        targets += [p for p in job.glob("source.*")] + [job / "audio.wav"]
    notes: list[str] = []
    if deliver:
        deliver.mkdir(parents=True, exist_ok=True)
        stem = ascii_name(job.name)
        for f in (job / "final.mp4", job / "final-nobgm.mp4"):
            if f.exists():
                dst = deliver / f"{stem}{f.stem[len('final'):]}.mp4"
                if not dry:
                    shutil.copy2(f, dst)
                notes.append(f"chép {f.name} → {dst}")
                targets.append(f)
        if not dry:
            (job / "delivered.json").write_text(json.dumps({"to": str(deliver), "notes": notes}, ensure_ascii=False,
                                                           indent=2), encoding="utf-8")
    tmp = Path(tempfile.gettempdir())
    import time
    # Chỉ bundle cũ hơn 30 phút: không đụng lần render/chụp ảnh đang chạy song song.
    targets += [p for p in tmp.glob("remotion-webpack-bundle-*") if p.is_dir() and time.time() - p.stat().st_mtime > 1800]
    freed = 0
    for t in targets:
        if not t.exists():
            continue
        freed += _size(t)
        if dry:
            continue
        if t.is_dir():
            shutil.rmtree(t, ignore_errors=True)
        else:
            t.unlink(missing_ok=True)
    return freed, notes


def cmd_clean(a) -> int:
    job = Path(a.job).resolve()
    if not (job / "job.json").exists():
        raise SystemExit(f"Không phải thư mục job: {job}")
    freed, notes = clean_job(job, Path(a.deliver).resolve() if a.deliver else None, a.deep, a.dry_run)
    for n in notes:
        print(n)
    print(f"{'SẼ GIẢI PHÓNG' if a.dry_run else 'ĐÃ GIẢI PHÓNG'} {freed / 1e6:.0f} MB · giữ kịch bản, lời đọc, mã cảnh "
          f"(render lại được: status sẽ báo bước render)")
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
    _branding_args(p)
    p.add_argument("--no-branding", action="store_true", help="người dùng không muốn logo/intro/outro")
    p = sub.add_parser("brief"); p.add_argument("--job", required=True)
    _branding_args(p)
    p.add_argument("--none", action="store_true", help="không logo, không intro, không outro")
    p = sub.add_parser("status"); p.add_argument("--job", required=True)
    p = sub.add_parser("done"); p.add_argument("--job", required=True)
    p.add_argument("--step", required=True, choices=["ideas", "rewrite", "shotlist"])
    p = sub.add_parser("report"); p.add_argument("--job", required=True)
    p = sub.add_parser("clean", help="dọn file trung gian sau khi video đã chốt")
    p.add_argument("--job", required=True)
    p.add_argument("--deliver", help="chép final*.mp4 ra thư mục này rồi xoá bản trong job")
    p.add_argument("--deep", action="store_true", help="xoá thêm source.* và audio.wav")
    p.add_argument("--dry-run", action="store_true", help="chỉ báo sẽ xoá bao nhiêu")
    a = ap.parse_args(argv)
    return {"init": cmd_init, "brief": cmd_brief, "status": cmd_status, "done": cmd_done,
            "report": cmd_report, "clean": cmd_clean}[a.cmd](a)


def _branding_args(p) -> None:
    p.add_argument("--channel", help="tên kênh (hiện ở intro/outro)")
    p.add_argument("--logo", help="ảnh logo (PNG nền trong suốt là đẹp nhất)")
    p.add_argument("--logo-pos", default="top-right", choices=list(branding.POSITIONS))
    p.add_argument("--logo-size", type=float, default=0.12, help="tỉ lệ chiều ngang khung (0.05–0.3)")
    p.add_argument("--logo-opacity", type=float, default=0.9)
    p.add_argument("--intro", type=float, help="độ dài intro, giây (1–6)")
    p.add_argument("--intro-title", help="chữ lớn ở intro (mặc định: tên kênh)")
    p.add_argument("--no-intro-sound", action="store_true", help="intro không có tiếng (mặc định: có tiếng tự sinh)")
    p.add_argument("--outro", type=float, help="độ dài outro kêu gọi theo dõi, giây (2–10)")
    p.add_argument("--outro-text", help="câu kêu gọi, vd. 'Theo dõi kênh … để xem thêm'")
    p.add_argument("--no-outro-voice", action="store_true", help="outro chỉ hiện chữ, không đọc")


if __name__ == "__main__":
    sys.exit(main())
