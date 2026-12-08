import wave
from types import SimpleNamespace

import numpy as np
import pytest

import transcribe
from vremake import config


def _seg(i, text, lp=-0.2, nsp=0.01):
    return SimpleNamespace(id=i, start=float(i), end=float(i) + 1, text=text, avg_logprob=lp, no_speech_prob=nsp)


def test_flags_low_confidence():
    info = SimpleNamespace(language="vi", duration=3.0)
    t = transcribe.to_transcript([_seg(0, " a", lp=-1.5), _seg(1, " b", nsp=0.8), _seg(2, " c")], info)
    flags = [s["flags"] for s in t["segments"]]
    assert "low_confidence" in flags[0]
    assert "no_speech" in flags[1]
    assert flags[2] == []
    assert t["segments"][0]["text"] == "a"


def test_beyond_duration_flagged_and_clamped():
    info = SimpleNamespace(language="en", duration=2.0)
    t = transcribe.to_transcript([_seg(0, " a"), _seg(5, " ghost")], info)
    ghost = t["segments"][1]
    assert "beyond_duration" in ghost["flags"] and ghost["end"] <= 5.0 and ghost["start"] <= ghost["end"]
    assert t["segments"][0]["flags"] == []


def test_empty_speech_exits_3():
    info = SimpleNamespace(language="vi", duration=3.0)
    with pytest.raises(transcribe.NoSpeech) as e:
        transcribe.to_transcript([_seg(0, "   ")], info)
    assert "Video không có lời nói" in str(e.value)


def test_unicode_path(tmp_path):
    d = tmp_path / "Toán Casio"
    d.mkdir()
    src = d / "a b.wav"
    sr = 22050
    sig = (np.sin(2 * np.pi * 440 * np.arange(sr) / sr) * 10000).astype(np.int16)
    with wave.open(str(src), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(sig.tobytes())
    out = d / "ra ngoài.wav"
    transcribe.extract_audio(src, out, config.ffmpeg())
    with wave.open(str(out), "rb") as w:
        assert w.getframerate() == 16000 and w.getnchannels() == 1
