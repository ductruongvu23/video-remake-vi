"""Tách âm thanh và chép lời có mốc thời gian.

    python scripts/transcribe.py VIDEO --job JOB [--model large-v3-turbo]

Ghi JOB/source.<ext>, JOB/audio.wav (16 kHz mono), JOB/transcript.json.
Mã thoát: 0 xong; 2 lỗi đầu vào/ffmpeg; 3 video không có lời nói.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vremake import config, schemas, state  # noqa: E402

LOW_CONF = -1.0
NO_SPEECH = 0.6


class NoSpeech(RuntimeError):
    pass


def extract_audio(video: Path, out_wav: Path, ffmpeg: str) -> None:
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(video),
           "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(out_wav)]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg lỗi: " + r.stderr.decode("utf-8", "replace")[-800:])


def to_transcript(segments, info) -> dict:
    segs = []
    for s in segments:
        text = s.text.strip()
        if not text:
            continue
        flags = []
        if s.avg_logprob < LOW_CONF:
            flags.append("low_confidence")
        if s.no_speech_prob > NO_SPEECH:
            flags.append("no_speech")
        dur = getattr(info, "duration", 0) or 0
        end = s.end
        if dur and s.end > dur + 0.5:  # mốc vượt độ dài video: whisper hay "bịa" ở cuối → đánh dấu, kẹp mốc
            flags.append("beyond_duration")
            end = max(s.start, dur)
        segs.append({"id": len(segs), "start": round(min(s.start, end), 3), "end": round(end, 3),
                     "text": text, "avg_logprob": round(s.avg_logprob, 4), "flags": flags})
    if not segs:
        raise NoSpeech("Video không có lời nói — không có gì để viết lại.")
    return {"language": info.language, "duration": round(info.duration, 3), "segments": segs}


def run(video: Path, job: Path, model: str) -> dict:
    job.mkdir(parents=True, exist_ok=True)
    src = job / ("source" + video.suffix.lower())  # tên ASCII, tránh lỗi đường dẫn có dấu
    if not src.exists() or src.stat().st_size != video.stat().st_size:
        shutil.copyfile(video, src)
    wav = job / "audio.wav"
    extract_audio(src, wav, config.ffmpeg())
    from faster_whisper import WhisperModel
    m = WhisperModel(model, device="cpu", compute_type="int8")
    # Đưa mảng numpy thay vì đường dẫn: tránh phụ thuộc PyAV (lệch phiên bản giữa av và faster-whisper).
    import soundfile as sf
    samples, _sr = sf.read(str(wav), dtype="float32")
    segments, info = m.transcribe(samples, vad_filter=True, word_timestamps=False, beam_size=5)
    t = to_transcript(list(segments), info)
    out = job / "transcript.json"
    schemas.dump(t, out, "transcript")
    state.mark_done(job, "transcribe", [src], [wav, out])
    return t


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("video", type=Path)
    ap.add_argument("--job", type=Path, required=True)
    ap.add_argument("--model", default=config.load().get("whisper_model", "large-v3-turbo"))
    a = ap.parse_args()
    if not a.video.exists():
        print(f"Không thấy video: {a.video}", file=sys.stderr)
        return 2
    try:
        t = run(a.video, a.job, a.model)
    except NoSpeech as e:
        print(str(e), file=sys.stderr)
        return 3
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        return 2
    flagged = sum(1 for s in t["segments"] if s["flags"])
    print(f"OK ngôn ngữ={t['language']} đoạn={len(t['segments'])} thời lượng={t['duration']}s "
          f"đoạn cần chú ý={flagged}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
