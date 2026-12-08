import json

import new_project as np_


def _job(tmp_path):
    job = tmp_path / "job"
    (job / "clips").mkdir(parents=True)
    (job / "narration.wav").write_bytes(b"RIFF")
    (job / "clips" / "quay màn hình.mp4").write_bytes(b"x")
    shotlist = {"aspect": "16:9", "fps": 60, "shots": [
        {"id": "S01", "idea_ids": ["I01"], "start": 0, "end": 2, "kind": "playwright", "card": None,
         "style_key": None, "transition_in": "cut", "clip": "clips/quay màn hình.mp4"}]}
    timing = {"tempo": 1.12, "voice": "x", "sample_rate": 48000,
              "sentences": [{"idx": 0, "idea_id": "I01", "text": "a", "start": 0, "end": 1.5}]}
    (job / "shotlist.json").write_text(json.dumps(shotlist, ensure_ascii=False), encoding="utf-8")
    (job / "timing.json").write_text(json.dumps(timing), encoding="utf-8")
    return job


def test_ascii_name():
    assert np_.ascii_name("quay màn hình.mp4") == "quay-man-hinh.mp4"
    assert np_.ascii_name("Đồ thị (1).MP4") == "do-thi-1.mp4"


def test_new_project_ascii_public(tmp_path):
    job = _job(tmp_path)
    proj = np_.build(job, link_node_modules=False)
    pub = proj / "public"
    names = sorted(p.relative_to(pub).as_posix() for p in pub.rglob("*") if p.is_file())
    assert all(n.isascii() for n in names)
    props = json.loads((pub / "props.json").read_text(encoding="utf-8"))
    assert props["shotlist"]["shots"][0]["clip"] == "clips/quay-man-hinh.mp4"
    assert (pub / "clips" / "quay-man-hinh.mp4").exists()
    assert props["audio"] == "narration.wav" and props["bgm"] is None
    assert (proj / "src" / "Remake.tsx").exists()


def test_rebuild_keeps_agent_shots(tmp_path):
    job = _job(tmp_path)
    proj = np_.build(job, link_node_modules=False)
    (proj / "src" / "shots" / "S01.tsx").write_text("// của agent", encoding="utf-8")
    (proj / "src" / "shots" / "index.ts").write_text("// sổ của agent", encoding="utf-8")
    np_.build(job, link_node_modules=False)
    assert (proj / "src" / "shots" / "S01.tsx").read_text(encoding="utf-8") == "// của agent"
    assert (proj / "src" / "shots" / "index.ts").read_text(encoding="utf-8") == "// sổ của agent"
