"""Âm thanh intro tự sinh, khớp mốc hình của Branding.Intro (remotion/src/Branding.tsx).

Mốc hình (k = min(1, giây/2)): chớp sáng + logo bật 0.1k s · vòng sáng vẽ 0.05k–0.75k · vệt sáng quét 0.55k–1.05k ·
mờ ra (seconds−0.3)–seconds. Âm thanh tương ứng: boom trầm · tiếng vút lên · lấp lánh hợp âm Đô trưởng ·
nền hợp âm nhẹ · whoosh chuyển cảnh. Không cần file nhạc ngoài, không bản quyền; cùng tham số → cùng byte.
"""
from __future__ import annotations

import io
import wave
from pathlib import Path

import numpy as np

SR = 48000


def _lowpass(x: np.ndarray, a: float) -> np.ndarray:
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc)
        y[i] = acc
    return y


def synth(seconds: float) -> np.ndarray:
    """Trả mảng stereo float (N, 2), đỉnh −2 dBFS."""
    n = int(SR * seconds)
    t = np.arange(n) / SR
    k = min(1.0, seconds / 2.0)
    rng = np.random.default_rng(7)

    def env(start: float, attack: float, decay: float) -> np.ndarray:
        e = np.zeros(n)
        a = (t >= start) & (t < start + attack)
        e[a] = (t[a] - start) / attack
        d = t >= start + attack
        e[d] = np.exp(-(t[d] - start - attack) / decay)
        return e

    left = np.zeros(n)
    right = np.zeros(n)
    # Boom khi logo bật: sub quét 70→38 Hz + tiếng nổ ngắn.
    hit = 0.08 * k
    f = 38 + 32 * np.exp(-np.clip(t - hit, 0, None) / 0.12)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(hit, 0.008, 0.45) * 0.9
    click = _lowpass(rng.standard_normal(n), 0.25) * env(hit, 0.002, 0.05) * 0.6
    left += boom + click
    right += boom + click
    # Vút lên theo vòng sáng.
    r0, r1 = 0.05 * k, 0.75 * k
    fs = 300 + 1200 * np.clip((t - r0) / (r1 - r0), 0, 1) ** 1.5
    ps = 2 * np.pi * np.cumsum(fs) / SR
    rise = np.clip((t - r0) / (r1 - r0 - 0.1 * k), 0, 1) * np.exp(-np.clip(t - r1, 0, None) / 0.05)
    left += np.sin(ps) * rise * 0.10
    right += np.sin(ps * 1.003) * rise * 0.10
    # Lấp lánh khi vệt sáng quét: C7–E7–G7–C8 lần lượt, lệch trái phải.
    for i, (hz, on) in enumerate([(2093, 0.58), (2637, 0.68), (3136, 0.78), (4186, 0.88)]):
        tone = np.sin(2 * np.pi * hz * t) * env(on * k, 0.004, 0.35) * 0.12
        pan = 0.3 + 0.4 * (i % 2)
        left += tone * (1 - pan)
        right += tone * pan
    # Nền hợp âm Đô trưởng, tắt dần cuối intro.
    pad = sum(np.sin(2 * np.pi * hz * t) for hz in (130.8, 196.0, 261.6, 329.6)) / 4
    pad_env = np.clip((t - 0.1 * k) / 0.3, 0, 1) * np.clip((seconds - t) / 0.4, 0, 1)
    left += pad * pad_env * 0.12
    right += pad * pad_env * 0.12
    # Whoosh chuyển vào nội dung.
    w0 = max(0.0, seconds - 0.45)
    w_env = np.clip((t - w0) / 0.35, 0, 1) ** 2 * np.clip((seconds - t) / 0.08, 0, 1)
    nz = rng.standard_normal(n)
    wl = _lowpass(nz, 0.08) - _lowpass(nz, 0.01)
    left += wl * w_env * 0.9
    right += np.roll(wl, 40) * w_env * 0.9

    st = np.stack([left, right], axis=1)
    st *= 10 ** (-2 / 20) / max(1e-9, float(np.max(np.abs(st))))
    fade = int(0.004 * SR)
    st[:fade] *= np.linspace(0, 1, fade)[:, None]
    return st


def wav_bytes(seconds: float) -> bytes:
    pcm = (synth(seconds) * 32767).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


def write(path: Path, seconds: float) -> bool:
    """Ghi file nếu nội dung khác bản đang có (giữ nguyên thời điểm sửa → không làm render lại tiếng). Trả True nếu đã ghi."""
    data = wav_bytes(seconds)
    if path.exists() and path.read_bytes() == data:
        return False
    path.write_bytes(data)
    return True
