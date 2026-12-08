"""Đọc kịch bản bằng VieNeu-TTS V3 Turbo, tăng tốc 1.10–1.15, xuất mốc thời gian từng câu.

    python scripts/narrate.py --job JOB [--voice "Hải Đăng"] [--tempo 1.12] [--synth vieneu|fake]
    python scripts/narrate.py --job JOB --outro-only        # chỉ đọc câu kêu gọi của outro

Ghi JOB/narration.wav (48 kHz mono, −14 LUFS) và JOB/timing.json; nếu job có outro đọc thành tiếng thì thêm
JOB/outro.wav (câu kêu gọi trong job.json → branding.outro, cùng giọng và tốc độ).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_fidelity_static import parse_script  # noqa: E402
from vremake import config, normalize_vi, schemas, state  # noqa: E402

TEMPO_MIN, TEMPO_MAX, TEMPO_DEFAULT = 1.10, 1.15, 1.12
GAP_SENTENCE, GAP_IDEA, GAP_CHUNK = 0.25, 0.5, 0.12
TARGET_LUFS, PEAK_DBFS = -14.0, -1.0
SILENCE_DBFS = -45.0


def validate_tempo(x: float) -> float:
    x = round(float(x), 4)
    if not (TEMPO_MIN <= x <= TEMPO_MAX):
        raise ValueError(f"tempo {x} nằm ngoài khoảng cho phép [{TEMPO_MIN}, {TEMPO_MAX}]")
    return x


def chunk(text: str, limit: int = 200) -> list[str]:
    text = text.strip()
    if len(text) <= limit:
        return [text]
    pieces = [p.strip() for p in re.split(r"(?<=[,;:])\s+", text) if p.strip()]
    out: list[str] = []
    cur = ""
    for p in pieces:
        while len(p) > limit:  # vế không có dấu phẩy mà vẫn quá dài: cắt theo khoảng trắng
            cut = p.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            if cur:
                out.append(cur); cur = ""
            out.append(p[:cut].strip()); p = p[cut:].strip()
        cand = f"{cur} {p}".strip() if cur else p
        if len(cand) <= limit:
            cur = cand
        else:
            out.append(cur); cur = p
    if cur:
        out.append(cur)
    return out


def trim_silence(a: np.ndarray, sr: int, db: float = SILENCE_DBFS) -> np.ndarray:
    if a.size == 0:
        return a
    thr = 10 ** (db / 20)
    idx = np.flatnonzero(np.abs(a) > thr)
    if idx.size == 0:
        return a[:0]
    pad = int(0.03 * sr)
    return a[max(0, idx[0] - pad): min(len(a), idx[-1] + pad)]


def apply_tempo(a: np.ndarray, sr: int, tempo: float, ffmpeg: str) -> np.ndarray:
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / "i.wav", Path(d) / "o.wav"
        sf.write(src, a, sr, subtype="FLOAT")
        r = subprocess.run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
                            "-filter:a", f"atempo={tempo}", "-ar", str(sr), "-ac", "1", str(dst)], capture_output=True)
        if r.returncode != 0:
            raise RuntimeError("ffmpeg atempo lỗi: " + r.stderr.decode("utf-8", "replace")[-500:])
        out, _ = sf.read(dst, dtype="float32")
    return out


def assemble(clips: list[tuple[str, np.ndarray]], sr: int) -> tuple[np.ndarray, list[dict]]:
    parts: list[np.ndarray] = []
    timing: list[dict] = []
    pos = 0
    prev = None
    for i, (idea, a) in enumerate(clips):
        if prev is not None:
            gap = int(round((GAP_IDEA if idea != prev else GAP_SENTENCE) * sr))
            parts.append(np.zeros(gap, dtype=np.float32)); pos += gap
        timing.append({"idx": i, "idea_id": idea, "start": round(pos / sr, 4), "end": round((pos + len(a)) / sr, 4)})
        parts.append(a.astype(np.float32)); pos += len(a)
        prev = idea
    return (np.concatenate(parts) if parts else np.zeros(0, np.float32)), timing


def loudnorm(a: np.ndarray, sr: int, ffmpeg: str) -> np.ndarray:
    """Chuẩn hoá −14 LUFS kèm giới hạn đỉnh −1 dBTP (bộ lọc loudnorm của ffmpeg, có limiter).

    Chỉ hạ gain thì giọng TTS có đỉnh nhọn sẽ bị kéo xuống quá nhỏ, nên cần limiter thật.
    """
    with tempfile.TemporaryDirectory() as d:
        src, dst = Path(d) / "i.wav", Path(d) / "o.wav"
        sf.write(src, a, sr, subtype="FLOAT")
        base = f"loudnorm=I={TARGET_LUFS}:TP={PEAK_DBFS}:LRA=11"
        # Lượt 1: đo; lượt 2: áp số đo được (chính xác hơn chế độ một lượt với clip ngắn).
        m = subprocess.run([ffmpeg, "-hide_banner", "-i", str(src), "-af", base + ":print_format=json",
                            "-f", "null", "-"], capture_output=True)
        txt = m.stderr.decode("utf-8", "replace")
        af = base
        try:
            import json as _json
            meas = _json.loads(txt[txt.rindex("{"): txt.rindex("}") + 1])
            af = (f"{base}:measured_I={meas['input_i']}:measured_TP={meas['input_tp']}"
                  f":measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}"
                  f":offset={meas['target_offset']}")
        except (ValueError, KeyError):
            pass
        r = subprocess.run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
                            "-af", af, "-ar", str(sr), "-ac", "1", str(dst)], capture_output=True)
        if r.returncode != 0:
            raise RuntimeError("ffmpeg loudnorm lỗi: " + r.stderr.decode("utf-8", "replace")[-500:])
        out, _ = sf.read(dst, dtype="float32")
    # loudnorm có thể lệch vài mẫu; giữ đúng độ dài để timing khớp.
    if len(out) >= len(a):
        return out[: len(a)]
    return np.concatenate([out, np.zeros(len(a) - len(out), np.float32)])


def fake_synth(sr: int) -> Callable[[str], np.ndarray]:
    def synth(text: str) -> np.ndarray:
        n = int(0.06 * len(text) * sr)
        return (0.3 * np.sin(2 * np.pi * 220 * np.arange(n) / sr)).astype(np.float32)
    return synth


def vieneu_synth(voice: str) -> tuple[Callable[[str], np.ndarray], int]:
    from vieneu import Vieneu
    tts = Vieneu()
    return (lambda text: np.asarray(tts.infer(text, voice=voice), dtype=np.float32).reshape(-1)), tts.sample_rate


def spoken_text(text: str, lex: dict[str, str], full: bool) -> str:
    """Mặc định đọc nguyên văn (VieNeu tự xử lý số/ký hiệu, nghe tự nhiên hơn); chỉ thay các từ trong lex.
    full=True (--normalize): chuyển cả số, công thức, ký hiệu sang chữ bằng normalize_vi."""
    if full:
        return normalize_vi.normalize(text, lex)
    return normalize_vi._apply_lexicon(text, lex) if lex else text


def run(job: Path, voice: str, tempo: float, synth_kind: str, normalize: bool = False) -> dict:
    tempo = validate_tempo(tempo)
    sents = parse_script((job / "script.vi.md").read_text(encoding="utf-8"))
    bad = [s for s in sents if not s.idea_id]
    if bad:
        raise ValueError(f"script.vi.md có dòng thiếu mã ý: {bad[0].text[:60]}")
    lex = normalize_vi.load_lexicon(config.PACKAGE_DIR / "dict" / "pronunciation.vi.tsv") if normalize else {}
    extra = job / "pronunciation.tsv"
    if extra.exists():
        lex.update(normalize_vi.load_lexicon(extra))
    if synth_kind == "fake":
        sr = 48000; synth = fake_synth(sr)
    else:
        synth, sr = vieneu_synth(voice)
    ff = config.ffmpeg()
    clips: list[tuple[str, np.ndarray]] = []
    for n, s in enumerate(sents, 1):
        spoken = spoken_text(s.text, lex, normalize)
        pieces = []
        for c in chunk(spoken):
            pieces.append(trim_silence(synth(c), sr))
            pieces.append(np.zeros(int(GAP_CHUNK * sr), np.float32))
        a = np.concatenate(pieces[:-1]) if pieces else np.zeros(0, np.float32)
        clips.append((s.idea_id, apply_tempo(a, sr, tempo, ff)))
        print(f"  [{n}/{len(sents)}] {s.idea_id} {spoken[:70]}", flush=True)
    audio, timing = assemble(clips, sr)
    audio = loudnorm(audio, sr, ff)
    sf.write(job / "narration.wav", audio, sr, subtype="PCM_16")
    for t, s in zip(timing, sents):
        t["text"] = s.text
    out = {"normalize": normalize, "tempo": tempo, "voice": voice if synth_kind != "fake" else "fake", "sample_rate": sr, "sentences": timing}
    schemas.dump(out, job / "timing.json", "timing")
    state.mark_done(job, "narrate", [job / "script.vi.md"], [job / "narration.wav", job / "timing.json"])
    run_outro(job, voice, tempo, synth_kind, synth=(synth, sr))
    return out


def _outro_cfg(job: Path) -> dict | None:
    jj = job / "job.json"
    if not jj.exists():
        return None
    from vremake import branding
    b = branding.of_job(json.loads(jj.read_text(encoding="utf-8")))
    ot = (b or {}).get("outro")
    return ot if ot and ot.get("voice") and ot.get("text") else None


def run_outro(job: Path, voice: str, tempo: float, synth_kind: str, synth=None) -> Path | None:
    """Đọc câu kêu gọi của outro (job.json → branding.outro) thành JOB/outro.wav. Không đụng timing.json:
    câu này nằm ngoài kịch bản đã kiểm ý. Không cần outro có tiếng → xoá outro.wav cũ (nếu có), trả None."""
    ot = _outro_cfg(job)
    dst = job / "outro.wav"
    if ot is None:
        dst.unlink(missing_ok=True)
        return None
    tempo = validate_tempo(tempo)
    if synth is None:
        if synth_kind == "fake":
            synth = (fake_synth(48000), 48000)
        else:
            synth = vieneu_synth(voice)
    fn, sr = synth
    ff = config.ffmpeg()
    pieces = []
    for c in chunk(ot["text"]):
        pieces.append(trim_silence(fn(c), sr))
        pieces.append(np.zeros(int(GAP_CHUNK * sr), np.float32))
    a = apply_tempo(np.concatenate(pieces[:-1]), sr, tempo, ff)
    a = loudnorm(a, sr, ff)
    sf.write(dst, a, sr, subtype="PCM_16")
    dur = len(a) / sr
    room = float(ot["seconds"]) - 0.4
    if dur > room:
        print(f"CẢNH BÁO: câu outro đọc mất {dur:.1f}s > outro {ot['seconds']}s — rút gọn câu hoặc tăng --outro "
              f"(vremake_cli.py brief).", file=sys.stderr)
    print(f"OK outro.wav {dur:.1f}s: {ot['text']}")
    return dst


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", type=Path, required=True)
    ap.add_argument("--voice", default="Hải Đăng")
    ap.add_argument("--tempo", type=float, default=TEMPO_DEFAULT)
    ap.add_argument("--synth", choices=["vieneu", "fake"], default="vieneu")
    ap.add_argument("--normalize", action="store_true",
                    help="chuyển số/công thức/ký hiệu sang chữ trước khi đọc (mặc định: đọc nguyên văn)")
    ap.add_argument("--outro-only", action="store_true",
                    help="chỉ đọc câu kêu gọi của outro (job.json → branding.outro) thành outro.wav")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.outro_only:
        try:
            p = run_outro(a.job.resolve(), a.voice, a.tempo, a.synth)
        except ValueError as e:
            print(str(e), file=sys.stderr)
            return 2
        if p is None:
            print("Job không có outro đọc thành tiếng — không cần outro.wav.")
        return 0
    try:
        out = run(a.job, a.voice, a.tempo, a.synth, a.normalize)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    dur = out["sentences"][-1]["end"]
    print(f"OK {len(out['sentences'])} câu, {dur:.1f}s, tempo={out['tempo']}, giọng={out['voice']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
