import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import narrate
from vremake import schemas

SR = 48000


def test_tempo_bounds():
    for bad in (1.09, 1.16, 1.0, 1.5):
        with pytest.raises(ValueError):
            narrate.validate_tempo(bad)
    assert narrate.validate_tempo(1.10) == 1.10
    assert narrate.validate_tempo(1.15) == 1.15


def test_assemble_gaps():
    one = np.ones(SR, dtype=np.float32) * 0.1  # 1 giây
    audio, timing = narrate.assemble([("I01", one), ("I01", one), ("I02", one)], SR)
    assert timing[0]["start"] == 0.0
    assert abs(timing[1]["start"] - timing[0]["end"] - 0.25) <= 1 / SR
    assert abs(timing[2]["start"] - timing[1]["end"] - 0.5) <= 1 / SR
    assert abs(len(audio) / SR - timing[2]["end"]) <= 1 / SR


def test_chunk_long_sentence():
    s = ", ".join(["đây là một vế câu khá dài để kiểm tra việc tách câu"] * 9) + "."
    assert len(s) > 450
    parts = narrate.chunk(s, 200)
    assert all(len(p) <= 200 for p in parts)
    assert " ".join(parts).replace(" ,", ",") == s or "".join(p if i == 0 else " " + p for i, p in enumerate(parts)) == s


def test_chunk_short_untouched():
    assert narrate.chunk("Câu ngắn.", 200) == ["Câu ngắn."]


def test_spoken_text_default_is_verbatim():
    s = "Có 74 kỹ năng, giải x^2 = 4 trong 50% thời gian."
    assert narrate.spoken_text(s, {}, full=False) == s
    assert narrate.spoken_text("Mở Kadot ra", {"Kadot": "Gô-đô"}, full=False) == "Mở Gô-đô ra"
    assert "bảy mươi tư" in narrate.spoken_text(s, {}, full=True)


def test_cli_fake_synth_writes_timing(tmp_path):
    (tmp_path / "script.vi.md").write_text("[I01] Bấm SHIFT.\n[I01] Rồi CALC.\n[I02] Được x = 2.\n", encoding="utf-8")
    root = Path(__file__).resolve().parents[1]
    r = subprocess.run([sys.executable, str(root / "scripts" / "narrate.py"), "--job", str(tmp_path),
                        "--synth", "fake"], capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    t = json.loads((tmp_path / "timing.json").read_text(encoding="utf-8"))
    schemas.validate(t, "timing")
    assert t["tempo"] == 1.12
    assert [s["idea_id"] for s in t["sentences"]] == ["I01", "I01", "I02"]
    assert t["sentences"][0]["text"] == "Bấm SHIFT."  # phụ đề giữ chữ gốc
    assert (tmp_path / "narration.wav").stat().st_size > 1000
