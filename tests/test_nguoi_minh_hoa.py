"""Tài liệu kiểu người minh họa phải khớp mã, và gói đề bài chỉ kèm nó khi design.md yêu cầu."""
import re

from test_fast_lane import ROOT, _job, cb

DOC = (ROOT / "skills/compose/nguoi-minh-hoa.md").read_text(encoding="utf-8")
SHOTS = ROOT / "remotion/src/shots"


def test_doc_matches_code():
    art, things = ((SHOTS / f).read_text(encoding="utf-8") for f in ("art.tsx", "things.tsx"))
    names = re.search(r"import \{ (.+?) \} from './art'; *\nimport \{ Desk", DOC).group(1).split(", ")
    assert all(re.search(rf"export const {n}\b", art) for n in names)
    objects = DOC[DOC.index("- Đồ vật"):DOC.index("- Màu `C`")]
    documented = set(re.findall(r"\b([A-Z][a-z]+)\b", objects))
    assert set(re.findall(r"^export const (\w+)", things, re.M)) <= documented
    poses = re.findall(r"\b([a-z]+): \[\[", re.search(r"POSES = \{(.+?)\n\}", art, re.S).group(1))
    assert poses and all(re.search(rf"\b{v}\b", DOC) for v in poses)
    for kind in ("Mood", "Wear", "Hair", "Hat"):
        values = re.findall(r"'(\w+)'", re.search(rf"type {kind} = (.+?);", art, re.S).group(1))
        assert values and all(re.search(rf"\b{v}\b", DOC) for v in values), kind


def test_pack_includes_style_only_when_asked(tmp_path, monkeypatch):
    job = _job(tmp_path, monkeypatch)
    assert "## Dàn nhân vật" not in cb.write_pack(job, "S02").read_text(encoding="utf-8")
    (job / "design.md").write_text("Tranh phẳng có người minh họa: Nam, Cô", encoding="utf-8")
    assert "## Dàn nhân vật" in cb.write_pack(job, "S02").read_text(encoding="utf-8")
