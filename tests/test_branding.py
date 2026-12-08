import json

import pytest

import narrate
import new_project as np_
import vremake_cli as cli
from vremake import branding


def _png(p):
    p.write_bytes(b"\x89PNG\r\n\x1a\n")
    return p


def test_build_none_is_asked_but_empty():
    b = branding.build()
    assert b == {"asked": True, "channel": None, "logo": None, "intro": None, "outro": None}
    assert branding.of_job({"branding": b}) == b
    assert branding.of_job({}) is None
    assert branding.intro_seconds(b) == 0 and branding.outro_seconds(b) == 0


def test_build_full(tmp_path):
    logo = _png(tmp_path / "logo.png")
    b = branding.build(channel=" Toán Vui ", logo=str(logo), logo_pos="top-left", intro=2.5, outro=5)
    assert b["channel"] == "Toán Vui"
    assert b["logo"]["position"] == "top-left" and b["logo"]["path"] == str(logo.resolve())
    assert b["intro"] == {"seconds": 2.5, "title": None, "sound": True}
    assert b["outro"]["text"] == branding.DEFAULT_OUTRO and b["outro"]["voice"] is True
    s = branding.summary(b)
    assert "Toán Vui" in s and "intro 2.5 s" in s and "logo.png" in s


@pytest.mark.parametrize("kw", [
    {"logo": "khong-co.png"},
    {"intro": 9},
    {"outro": 1},
    {"logo_size": 0.5, "logo": "LOGO"},
])
def test_build_rejects(tmp_path, kw):
    if kw.get("logo") == "LOGO":
        kw["logo"] = str(_png(tmp_path / "l.png"))
    with pytest.raises(branding.BrandingError):
        branding.build(**kw)


def test_build_rejects_non_image(tmp_path):
    f = tmp_path / "logo.txt"; f.write_text("x")
    with pytest.raises(branding.BrandingError):
        branding.build(logo=str(f))


def _init(tmp_path, *extra):
    v = tmp_path / "a.mp4"; v.write_bytes(b"x")
    assert cli.main(["init", str(v), "--jobs-dir", str(tmp_path), *extra]) == 0
    return tmp_path / "a"


def test_status_asks_brief_first(tmp_path, capsys):
    job = _init(tmp_path)
    capsys.readouterr()
    cli.main(["status", "--job", str(job)])
    out = capsys.readouterr().out
    assert "BƯỚC TIẾP: brief" in out and "logo" in out.lower() and "outro" in out.lower()


def test_brief_then_status_moves_on(tmp_path, capsys):
    job = _init(tmp_path)
    assert cli.main(["brief", "--job", str(job), "--channel", "Kênh A", "--intro", "2", "--outro", "4",
                     "--outro-text", "Bấm theo dõi nhé!"]) == 0
    jd = json.loads((job / "job.json").read_text(encoding="utf-8"))
    assert jd["branding"]["outro"]["text"] == "Bấm theo dõi nhé!"
    capsys.readouterr()
    cli.main(["status", "--job", str(job)])
    out = capsys.readouterr().out
    assert "BƯỚC TIẾP: transcribe" in out and "Kênh A" in out


def test_brief_none(tmp_path):
    job = _init(tmp_path)
    assert cli.main(["brief", "--job", str(job), "--none"]) == 0
    jd = json.loads((job / "job.json").read_text(encoding="utf-8"))
    assert jd["branding"]["asked"] and jd["branding"]["logo"] is None


def test_brief_bad_value_returns_2(tmp_path):
    job = _init(tmp_path)
    assert cli.main(["brief", "--job", str(job), "--intro", "20"]) == 2


def test_init_with_branding(tmp_path):
    job = _init(tmp_path, "--no-branding")
    assert json.loads((job / "job.json").read_text(encoding="utf-8"))["branding"]["asked"]


def _job_with_outro(tmp_path, voice=True):
    job = tmp_path / "job"; job.mkdir()
    b = branding.build(channel="K", outro=5, outro_text="Theo dõi kênh nhé.", outro_voice=voice)
    (job / "job.json").write_text(json.dumps({"branding": b}, ensure_ascii=False), encoding="utf-8")
    return job


def test_outro_voice_fake(tmp_path):
    job = _job_with_outro(tmp_path)
    p = narrate.run_outro(job, "x", 1.12, "fake")
    assert p is not None and p.exists() and p.stat().st_size > 1000


def test_outro_no_voice_removes_wav(tmp_path):
    job = _job_with_outro(tmp_path, voice=False)
    (job / "outro.wav").write_bytes(b"old")
    assert narrate.run_outro(job, "x", 1.12, "fake") is None
    assert not (job / "outro.wav").exists()


def _project_job(tmp_path, b):
    job = tmp_path / "pj"
    job.mkdir()
    (job / "narration.wav").write_bytes(b"RIFF")
    shotlist = {"aspect": "9:16", "fps": 60, "shots": [
        {"id": "S01", "idea_ids": ["I01"], "start": 0, "end": 2, "kind": "card", "card": "x",
         "style_key": None, "transition_in": "cut"}]}
    timing = {"tempo": 1.12, "voice": "x", "sample_rate": 48000,
              "sentences": [{"idx": 0, "idea_id": "I01", "text": "a", "start": 0, "end": 1.5}]}
    (job / "shotlist.json").write_text(json.dumps(shotlist), encoding="utf-8")
    (job / "timing.json").write_text(json.dumps(timing), encoding="utf-8")
    (job / "job.json").write_text(json.dumps({"branding": b}, ensure_ascii=False), encoding="utf-8")
    return job


def test_new_project_branding_props(tmp_path):
    logo = _png(tmp_path / "Logo Kênh.png")
    b = branding.build(channel="K", logo=str(logo), intro=2, outro=4, outro_voice=True)
    job = _project_job(tmp_path, b)
    with pytest.raises(Exception):  # outro có đọc mà chưa có outro.wav
        np_.build(job, link_node_modules=False)
    (job / "outro.wav").write_bytes(b"RIFF")
    proj = np_.build(job, link_node_modules=False)
    props = json.loads((proj / "public" / "props.json").read_text(encoding="utf-8"))
    pb = props["branding"]
    assert pb["logo"]["path"] == "logo.png" and (proj / "public" / "logo.png").exists()
    assert pb["intro"]["seconds"] == 2 and pb["outro"]["audio"] == "outro.wav"
    assert (proj / "public" / "outro.wav").exists()


def test_new_project_no_branding(tmp_path):
    job = _project_job(tmp_path, branding.build())
    proj = np_.build(job, link_node_modules=False)
    props = json.loads((proj / "public" / "props.json").read_text(encoding="utf-8"))
    assert props["branding"] is None or props["branding"]["logo"] is None
