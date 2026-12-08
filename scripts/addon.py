#!/usr/bin/env python3
"""Thêm cảnh mới vào video ĐÃ XONG mà không đọc lại / render lại cả video.

Đọc lại cả kịch bản sẽ đổi mốc thời gian của mọi câu → mọi đoạn phải render lại. Phần thêm vì vậy là một "job con"
có giọng đọc, timing, cảnh riêng; render riêng rồi chèn vào final.mp4 tại ranh giới một cảnh.

    PY addon.py init   --job JOB --name cach-dung --after S15        # tạo JOB/addons/cach-dung/ (+ script.vi.md mẫu)
    (viết JOB/addons/cach-dung/script.vi.md: dòng [I17] …, [I18] … — mã ý mới, tiếp số sau ý cuối)
    PY narrate.py      --job JOB/addons/cach-dung                     # đọc riêng phần thêm
    PY addon.py props  --job JOB --name cach-dung --shots S17,S18 [--transitions zoom-in,wipe-right]
    (viết cảnh src/shots/S17.tsx, S18.tsx trong JOB/remotion như cảnh thường, đăng ký ở shots/index.ts)
    PY addon.py render --job JOB --name cach-dung [--sheet]          # → addons/cach-dung/clip.mp4 (+ bảng gộp ảnh)
    PY addon.py splice --job JOB                                      # chèn MỌI phần thêm vào final.mp4

`splice` giữ bản gốc ở final-base.mp4 và luôn chèn từ bản gốc → chạy lại bao nhiêu lần cũng không bị chèn trùng.
Render lại video chính (render.mjs ghi đè final.mp4) → chạy lại `splice`. Hình chỉ mã hoá lại một lần khi ghép (~1 phút).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vremake import config  # noqa: E402

STATE = "addons.json"


def _addon_dir(job: Path, name: str) -> Path:
    return job / "addons" / name


def _read(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _write(p: Path, obj) -> None:
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def _last_idea(job: Path) -> int:
    import re
    ids = [int(m) for m in re.findall(r"^\[I(\d+)\]", (job / "script.vi.md").read_text(encoding="utf-8"), re.M)]
    for d in sorted((job / "addons").glob("*/script.vi.md")) if (job / "addons").exists() else []:
        ids += [int(m) for m in re.findall(r"^\[I(\d+)\]", d.read_text(encoding="utf-8"), re.M)]
    return max(ids, default=0)


def cmd_init(a) -> int:
    job = a.job.resolve()
    shots = _read(job / "shotlist.json")["shots"]
    if a.after not in {s["id"] for s in shots}:
        print(f"LỖI: không có cảnh {a.after} trong shotlist.json")
        return 2
    d = _addon_dir(job, a.name)
    d.mkdir(parents=True, exist_ok=True)
    jj = _read(job / "job.json")
    br = jj.get("branding")
    if isinstance(br, dict) and br.get("outro"):
        br["outro"]["voice"] = False  # phần thêm không có outro
    _write(d / "job.json", jj)
    _write(d / "addon.json", {"name": a.name, "after": a.after})
    sp = d / "script.vi.md"
    if not sp.exists():
        n = _last_idea(job) + 1
        sp.write_text(f"[I{n:02d}] (câu thứ nhất của ý mới)\n[I{n + 1:02d}] (ý mới tiếp theo)\n", encoding="utf-8")
    print(f"OK {d}\nViết {sp} (mã ý tiếp số từ I{_last_idea(job) + 1:02d} nếu chưa sửa), rồi:\n"
          f"  PY narrate.py --job \"{d}\"\n  PY addon.py props --job \"{job}\" --name {a.name} --shots S..,S..")
    return 0


def shot_bounds(sentences: list[dict], n_shots: int) -> list[tuple[list[str], float, float]]:
    """Một cảnh mỗi ý (theo thứ tự xuất hiện); nhiều ý hơn số cảnh thì gộp ý cuối vào cảnh cuối.
    Ranh giới = giữa khoảng lặng hai ý; cảnh cuối kéo thêm 0.4 s."""
    ideas: list[str] = []
    for s in sentences:
        if s["idea_id"] not in ideas:
            ideas.append(s["idea_id"])
    if n_shots > len(ideas):
        raise ValueError(f"{n_shots} cảnh nhưng chỉ có {len(ideas)} ý")
    groups = [[i] for i in ideas[:n_shots - 1]] + [ideas[n_shots - 1:]]
    first = lambda g: min(s["start"] for s in sentences if s["idea_id"] in g)  # noqa: E731
    last = lambda g: max(s["end"] for s in sentences if s["idea_id"] in g)  # noqa: E731
    cuts = [0.0] + [round((last(groups[k]) + first(groups[k + 1])) / 2, 2) for k in range(len(groups) - 1)]
    cuts.append(round(last(groups[-1]) + 0.4, 2))
    return [(groups[k], cuts[k], cuts[k + 1]) for k in range(len(groups))]


def cmd_props(a) -> int:
    job = a.job.resolve()
    d = _addon_dir(job, a.name)
    tm = d / "timing.json"
    if not tm.exists():
        print(f"LỖI: chưa đọc phần thêm — chạy narrate.py --job \"{d}\"")
        return 2
    timing = _read(tm)
    ids = [x.strip() for x in a.shots.split(",") if x.strip()]
    trs = [x.strip() for x in (a.transitions or "").split(",") if x.strip()]
    main_props = _read(job / "remotion" / "public" / "props.json")
    main_ids = {s["id"] for s in main_props["shotlist"]["shots"]}
    if clash := sorted(set(ids) & main_ids):
        print(f"LỖI: mã cảnh {', '.join(clash)} đã có trong video chính — đặt mã mới (vd. S17, S18…)")
        return 2
    shots = []
    for k, (g, s0, s1) in enumerate(shot_bounds(timing["sentences"], len(ids))):
        shots.append({"id": ids[k], "idea_ids": g, "start": s0, "end": s1, "kind": "card", "card": f"addon-{ids[k]}",
                      "style_key": f"addon-{ids[k]}", "transition_in": trs[k] if k < len(trs) else ("zoom-in" if k % 2 == 0 else "fade"),
                      "clip": None})
    audio = f"addon-{a.name}.wav"
    shutil.copy2(d / "narration.wav", job / "remotion" / "public" / audio)
    br = main_props.get("branding")
    if br:
        br = {**br, "intro": None, "outro": None}
    props = {"shotlist": {"aspect": main_props["shotlist"]["aspect"], "fps": 60, "shots": shots}, "timing": timing,
             "audio": audio, "bgm": None, "subtitles": main_props.get("subtitles", True), "branding": br}
    _write(d / "props.json", props)
    reg = (job / "remotion" / "src" / "shots" / "index.ts").read_text(encoding="utf-8")
    miss = [i for i in ids if i not in reg]
    for i, (g, s0, s1) in zip(ids, [(s["idea_ids"], s["start"], s["end"]) for s in shots]):
        print(f"  {i}: {','.join(g)} {s0:.2f}–{s1:.2f} s")
    print(f"OK {d / 'props.json'}" + (f"\nCHƯA ĐĂNG KÝ cảnh: {', '.join(miss)} — viết src/shots/<mã>.tsx và thêm vào "
                                       "shots/index.ts" if miss else ""))
    return 0


def _npx() -> list[str]:
    return ["npx.cmd" if os.name == "nt" else "npx", "remotion"]


def _ffmpeg() -> str:
    return config.ffmpeg()


def cmd_render(a) -> int:
    job = a.job.resolve()
    d = _addon_dir(job, a.name)
    props = d / "props.json"
    if not props.exists():
        print("LỖI: chưa có props.json — chạy addon.py props")
        return 2
    out = d / "clip.mp4"
    r = subprocess.run(_npx() + ["render", "src/index.ts", "Remake", str(out), f"--props={props}", "--codec=h264",
                                 "--audio-codec=aac", "--crf=18", "--log=error"], cwd=job / "remotion")
    if r.returncode != 0:
        return r.returncode
    print(f"OK {out}")
    if a.sheet:
        from contact_sheet import make_sheets
        p = _read(props)
        items = []
        for s in p["shotlist"]["shots"]:
            t = s["start"] + (s["end"] - s["start"]) * 0.7
            img = d / f"still-{s['id']}.jpg"
            subprocess.run([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(out),
                            "-frames:v", "1", str(img)], check=True)
            items.append((img, s["id"]))
        for sh in make_sheets(items, d / "sheet", p["shotlist"]["aspect"]):
            print(f"BẢNG: {sh}")
    return 0


def _stat(p: Path) -> str:
    st = p.stat()
    return f"{st.st_size}:{int(st.st_mtime)}"


def splice_plan(job: Path) -> list[tuple[float, Path, str]]:
    """[(giây cắt trong final-base, clip, tên)] theo thứ tự; giây cắt = intro + cuối cảnh `after`."""
    from vremake import branding
    shots = {s["id"]: s for s in _read(job / "shotlist.json")["shots"]}
    jj = job / "job.json"
    intro = branding.intro_seconds(branding.of_job(_read(jj))) if jj.exists() else 0.0
    plan = []
    for ad in sorted((job / "addons").glob("*/addon.json")) if (job / "addons").exists() else []:
        meta = _read(ad)
        clip = ad.parent / "clip.mp4"
        if not clip.exists():
            raise FileNotFoundError(f"Phần thêm {meta['name']} chưa render — chạy addon.py render --name {meta['name']}")
        plan.append((round(intro + shots[meta["after"]]["end"], 4), clip, meta["name"]))
    return sorted(plan, key=lambda x: x[0])


def cmd_splice(a) -> int:
    job = a.job.resolve()
    final, base = job / "final.mp4", job / "final-base.mp4"
    st_path = job / "addons" / STATE
    state = _read(st_path) if st_path.exists() else {}
    if not final.exists():
        print("LỖI: chưa có final.mp4 — render video chính trước")
        return 2
    # final.mp4 là bản đã chèn lần trước → chèn lại từ final-base.mp4; ngược lại final.mp4 là bản render mới → làm gốc.
    if not (base.exists() and state.get("final") == _stat(final)):
        shutil.copy2(final, base)
    plan = splice_plan(job)
    if not plan:
        print("Không có phần thêm nào (JOB/addons/*/addon.json)")
        return 0
    ins, fc, pos, k = [str(base)], [], 0.0, 0
    for i, (cut, clip, _) in enumerate(plan):
        ins.append(str(clip))
        fc.append(f"[0:v]trim={pos}:{cut},setpts=PTS-STARTPTS[v{k}];[0:a]atrim={pos}:{cut},asetpts=PTS-STARTPTS[a{k}]")
        fc.append(f"[{i + 1}:v]setpts=PTS-STARTPTS[v{k + 1}];[{i + 1}:a]asetpts=PTS-STARTPTS[a{k + 1}]")
        pos, k = cut, k + 2
    fc.append(f"[0:v]trim=start={pos},setpts=PTS-STARTPTS[v{k}];[0:a]atrim=start={pos},asetpts=PTS-STARTPTS[a{k}]")
    n = k + 1
    fc.append("".join(f"[v{j}][a{j}]" for j in range(n)) + f"concat=n={n}:v=1:a=1[v][a]")
    tmp = job / "final.splicing.mp4"
    cmd = [_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y"] + sum((["-i", x] for x in ins), []) + [
        "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
        "-pix_fmt", "yuv420p", "-r", "60", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart", str(tmp)]
    r = subprocess.run(cmd)
    if r.returncode != 0:
        tmp.unlink(missing_ok=True)
        return r.returncode
    os.replace(tmp, final)
    _write(st_path, {"final": _stat(final), "base": _stat(base), "inserted": [[c, n_] for c, _, n_ in plan]})
    print(f"OK {final} · chèn {len(plan)} phần thêm: " + ", ".join(f"{n_} sau {c:.2f} s" for c, _, n_ in plan)
          + f" · bản gốc: {base.name}")
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("--job", type=Path, required=True); p.add_argument("--name", required=True)
    p.add_argument("--after", required=True, help="chèn sau cảnh này (vd. S15)")
    p = sub.add_parser("props"); p.add_argument("--job", type=Path, required=True); p.add_argument("--name", required=True)
    p.add_argument("--shots", required=True, help="mã cảnh mới, một cảnh mỗi ý: S17,S18")
    p.add_argument("--transitions", help="chuyển cảnh từng cảnh, vd. zoom-in,wipe-right")
    p = sub.add_parser("render"); p.add_argument("--job", type=Path, required=True); p.add_argument("--name", required=True)
    p.add_argument("--sheet", action="store_true", help="xuất bảng gộp ảnh các cảnh để tự kiểm / rà soát")
    p = sub.add_parser("splice"); p.add_argument("--job", type=Path, required=True)
    a = ap.parse_args()
    return {"init": cmd_init, "props": cmd_props, "render": cmd_render, "splice": cmd_splice}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
