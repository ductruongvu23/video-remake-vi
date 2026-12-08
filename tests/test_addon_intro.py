"""Tiếng intro tự sinh, phần thêm (addon.py), khoá đoạn theo từng cảnh (seg_deps.mjs)."""
import io
import json
import shutil
import subprocess
import wave
from pathlib import Path

import pytest

import addon
import new_project as np_
from vremake import branding, intro_sfx

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


# ---- Tiếng intro ----

def test_intro_sfx_length_and_deterministic():
    data = intro_sfx.wav_bytes(2.0)
    with wave.open(io.BytesIO(data)) as w:
        assert (w.getnchannels(), w.getframerate(), w.getnframes()) == (2, 48000, 96000)
    assert intro_sfx.wav_bytes(2.0) == data  # cùng tham số → cùng byte (không làm render lại tiếng)
    with wave.open(io.BytesIO(intro_sfx.wav_bytes(1.5))) as w:
        assert w.getnframes() == 72000


def test_intro_sfx_write_only_when_changed(tmp_path):
    p = tmp_path / "intro_sfx.wav"
    assert intro_sfx.write(p, 2.0) is True
    assert intro_sfx.write(p, 2.0) is False
    assert intro_sfx.write(p, 2.5) is True


def test_branding_intro_sound_flag():
    assert branding.build(intro=2)["intro"]["sound"] is True
    assert branding.build(intro=2, intro_sound=False)["intro"]["sound"] is False
    assert "không tiếng" in branding.summary(branding.build(intro=2, intro_sound=False))


def _job(tmp_path, intro):
    job = tmp_path / "job"
    job.mkdir()
    (job / "narration.wav").write_bytes(b"RIFF")
    shot = {"id": "S01", "idea_ids": ["I01"], "start": 0, "end": 2, "kind": "card", "card": "x", "style_key": "x",
            "transition_in": "cut", "clip": None}
    (job / "shotlist.json").write_text(json.dumps({"aspect": "9:16", "fps": 60, "shots": [shot]}), encoding="utf-8")
    (job / "timing.json").write_text(json.dumps({"tempo": 1.12, "voice": "x", "sample_rate": 48000, "sentences": [
        {"idx": 0, "idea_id": "I01", "text": "a", "start": 0, "end": 1.5}]}), encoding="utf-8")
    (job / "job.json").write_text(json.dumps({"branding": intro}), encoding="utf-8")
    return job


def test_new_project_intro_sfx(tmp_path):
    job = _job(tmp_path, branding.build(intro=2))
    pub = np_.build(job, link_node_modules=False) / "public"
    props = json.loads((pub / "props.json").read_text(encoding="utf-8"))
    assert props["branding"]["intro"]["sfx"] == "intro_sfx.wav" and (pub / "intro_sfx.wav").exists()
    # tắt tiếng → bỏ file, sfx = None
    (job / "job.json").write_text(json.dumps({"branding": branding.build(intro=2, intro_sound=False)}), encoding="utf-8")
    np_.build(job, link_node_modules=False)
    props = json.loads((pub / "props.json").read_text(encoding="utf-8"))
    assert props["branding"]["intro"]["sfx"] is None and not (pub / "intro_sfx.wav").exists()


def test_old_job_without_sound_key_gets_sound(tmp_path):
    b = branding.build(intro=2)
    del b["intro"]["sound"]
    pub = np_.build(_job(tmp_path, b), link_node_modules=False) / "public"
    assert json.loads((pub / "props.json").read_text(encoding="utf-8"))["branding"]["intro"]["sfx"] == "intro_sfx.wav"


# ---- Phần thêm ----

SENTS = [{"idea_id": "I17", "start": 0.0, "end": 6.75}, {"idea_id": "I17", "start": 7.0, "end": 13.54},
         {"idea_id": "I18", "start": 14.04, "end": 18.36}, {"idea_id": "I18", "start": 18.61, "end": 24.17}]


def test_shot_bounds_one_shot_per_idea():
    assert addon.shot_bounds(SENTS, 2) == [(["I17"], 0.0, 13.79), (["I18"], 13.79, 24.57)]
    assert addon.shot_bounds(SENTS, 1) == [(["I17", "I18"], 0.0, 24.57)]
    with pytest.raises(ValueError):
        addon.shot_bounds(SENTS, 3)


def test_splice_plan_uses_intro_and_after_shot(tmp_path):
    job = _job(tmp_path, branding.build(intro=2))
    sl = json.loads((job / "shotlist.json").read_text(encoding="utf-8"))
    sl["shots"].append({**sl["shots"][0], "id": "S02", "start": 2, "end": 5})
    (job / "shotlist.json").write_text(json.dumps(sl), encoding="utf-8")
    for name, after in (("b", "S02"), ("a", "S01")):
        d = job / "addons" / name
        d.mkdir(parents=True)
        (d / "addon.json").write_text(json.dumps({"name": name, "after": after}), encoding="utf-8")
        (d / "clip.mp4").write_bytes(b"x")
    plan = addon.splice_plan(job)
    assert [(c, n) for c, _, n in plan] == [(4.0, "a"), (7.0, "b")]  # intro 2 s + cuối cảnh, theo thứ tự thời gian


def test_splice_plan_requires_rendered_clip(tmp_path):
    job = _job(tmp_path, None)
    d = job / "addons" / "x"
    d.mkdir(parents=True)
    (d / "addon.json").write_text(json.dumps({"name": "x", "after": "S01"}), encoding="utf-8")
    with pytest.raises(FileNotFoundError):
        addon.splice_plan(job)


# ---- Khoá đoạn theo từng cảnh ----

NODE_PROBE = """
import { coreFiles, shotDeps } from '%s';
import crypto from 'node:crypto'; import path from 'node:path';
const src = process.argv[2];
const h = (d) => crypto.createHash('sha1').update(d.map(([f, t]) => path.basename(f) + ':' + crypto.createHash('sha1').update(t).digest('hex')).join('|')).digest('hex');
console.log(JSON.stringify({ core: coreFiles(src).map((f) => path.relative(src, f).replace(/\\\\/g, '/')),
  S01: h(shotDeps(src, 'S01')), S02: h(shotDeps(src, 'S02')), S03: h(shotDeps(src, 'S03')) }));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="cần Node.js")
def test_seg_deps_per_shot(tmp_path):
    src = tmp_path / "src"
    (src / "shots").mkdir(parents=True)
    w = lambda p, t: (src / p).write_text(t, encoding="utf-8")  # noqa: E731
    w("index.ts", "import { Remake } from './Remake';\n")
    w("Remake.tsx", "import { SHOTS } from './shots';\nimport type { X } from './types';\nexport const Remake = 1;\n")
    w("types.ts", "export type X = 1;\n")
    w("shots/index.ts", "import { S01, S02 } from './Scenes';\nimport { S03 } from './S03';\nexport const SHOTS = {};\n")
    w("shots/kit.tsx", "import type { X } from '../types';\nexport const K = 1;\n")
    w("shots/Scenes.tsx", "import { K } from './kit';\nconst st = 1;\nexport const S01 = () => 1;\nexport const S02 = () => 2;\n")
    w("shots/S03.tsx", "export const S03 = () => 3;\n")
    probe = tmp_path / "probe.mjs"
    probe.write_text(NODE_PROBE % (SCRIPTS / "seg_deps.mjs").as_uri(), encoding="utf-8")
    run = lambda: json.loads(subprocess.run(["node", str(probe), str(src)], capture_output=True, text=True,  # noqa: E731
                                            check=True).stdout)
    a = run()
    assert sorted(a["core"]) == ["Remake.tsx", "index.ts", "types.ts"]  # kit/Scenes/S03 không phải file khung
    w("shots/Scenes.tsx", "import { K } from './kit';\nconst st = 1;\nexport const S01 = () => 1;\nexport const S02 = () => 22;\n")
    b = run()
    assert b["S01"] == a["S01"] and b["S02"] != a["S02"] and b["S03"] == a["S03"]  # sửa S02 chỉ đổi khoá S02
    w("shots/kit.tsx", "import type { X } from '../types';\nexport const K = 2;\n")
    c = run()
    assert c["S01"] != b["S01"] and c["S02"] != b["S02"] and c["S03"] == b["S03"]  # kit chỉ ảnh hưởng cảnh import nó
    w("shots/Scenes.tsx", "import { K } from './kit';\nconst st = 2;\nexport const S01 = () => 1;\nexport const S02 = () => 22;\n")
    d = run()
    assert d["S01"] != c["S01"] and d["S02"] != c["S02"]  # phần chung của file (helper) đổi → cả hai cảnh trong file
