import json

import pytest

import import_card as ic
import run_review as rr


def _fake_sc(tmp_path):
    sc = tmp_path / "sc"
    demo = sc / "demos" / "typography" / "big-word"
    demo.mkdir(parents=True)
    (demo / "BigWord.tsx").write_text(
        "import { useCurrentFrame } from 'remotion';\n"
        "export const BIG_WORD_DURATION = 90;\n"
        "const SANS = '-apple-system, Inter, sans-serif';\n"
        "const TEXT = 'Hello brand new world';\n"
        "export const BigWord: React.FC = () => null;\n", encoding="utf-8")
    card = sc / "references" / "shots" / "typography" / "big-word.md"
    card.parent.mkdir(parents=True)
    card.write_text("# big-word\n\n## 参考实现\n\n`demos/typography/big-word/`（主文件 BigWord.tsx）\n", encoding="utf-8")
    api = sc / "gallery" / "api"
    api.mkdir(parents=True)
    (api / "library.json").write_text(json.dumps({"cards": [
        {"name": "big-word", "source": "references/shots/typography/big-word.md"}]}), encoding="utf-8")
    return sc, demo


def test_card_source_follows_reference_section(tmp_path):
    sc, demo = _fake_sc(tmp_path)
    md, d = ic.card_source(sc, "big-word")
    assert md.name == "big-word.md" and d == demo


def test_card_source_unknown_card(tmp_path):
    sc, _ = _fake_sc(tmp_path)
    with pytest.raises(SystemExit):
        ic.card_source(sc, "nope")


def test_rewrite_shim_and_font(tmp_path):
    sc, demo = _fake_sc(tmp_path)
    f = ic._copy_tree(demo, tmp_path / "out")[0]
    ic._rewrite_remotion(f, "../../_shim")
    t = f.read_text(encoding="utf-8")
    assert "from '../../_shim'" in t and "'remotion'" not in t
    assert "'\"Be Vietnam Pro\", -apple-system, Inter, sans-serif'" in t
    ic._rewrite_remotion(f, "../../_shim")  # chạy lại không chèn font hai lần
    assert f.read_text(encoding="utf-8").count("Be Vietnam Pro") == 1
    comp_file, comp, dur = ic._main_component([f])
    assert (comp, dur) == ("BigWord", "BIG_WORD_DURATION")
    assert any("chữ cứng" in w for w in ic.warnings_for([f]))


def test_font_shorthand_keeps_size_first(tmp_path):
    f = tmp_path / "A.tsx"
    f.write_text("const a = '700 32px Inter, sans-serif';\nconst b = 'italic 600 2em/1.2 Arial, sans-serif';\n",
                 encoding="utf-8")
    ic._rewrite_remotion(f, "./_shim")
    t = f.read_text(encoding="utf-8")
    assert "'700 32px \"Be Vietnam Pro\", Inter, sans-serif'" in t
    assert "'italic 600 2em/1.2 \"Be Vietnam Pro\", Arial, sans-serif'" in t


def test_mono_stack_gets_vietnamese_mono_first(tmp_path):
    f = tmp_path / "A.tsx"
    f.write_text(
        "const M = '\"SF Mono\", \"JetBrains Mono\", Menlo, monospace';\n"
        "const N = \"Menlo, Consolas, monospace\";\n"
        "const S = '500 22px Menlo, monospace';\n", encoding="utf-8")
    ic._rewrite_remotion(f, "./_shim")
    t = f.read_text(encoding="utf-8")
    assert "'\"JetBrains Mono\", \"SF Mono\", Menlo, monospace'" in t
    assert "\"'JetBrains Mono', Menlo, Consolas, monospace\"" in t
    assert "'500 22px \"JetBrains Mono\", Menlo, monospace'" in t
    ic._rewrite_remotion(f, "./_shim")  # chạy lại không đổi gì
    assert f.read_text(encoding="utf-8") == t
    assert t.count("JetBrains Mono") == 3


def test_register_lists_only_shot_files(tmp_path):
    for n in ("S02", "S01", "DemoStage", "S10b"):
        (tmp_path / f"{n}.tsx").write_text("", encoding="utf-8")
    assert ic.register(tmp_path) == ["S01", "S02", "S10b"]
    idx = (tmp_path / "index.ts").read_text(encoding="utf-8")
    assert "import { S01 } from './S01';" in idx and "DemoStage" not in idx


def test_review_extract_and_write(tmp_path):
    raw = 'Nhận xét...\n```json\n{"issues": [{"shot": "S02", "severity": "nang", "note": "lộ logo"},' \
          ' {"shot": "S03", "severity": "nhe", "note": "chữ nhỏ"}], "summary": "Cần sửa S02."}\n```'
    obj = rr.extract(raw)
    (tmp_path / "report.md").write_text("# Báo cáo\n\n## Rà soát độc lập\n\n(chưa có)\n", encoding="utf-8")
    assert rr.write(tmp_path, obj, "codex") == 1
    rep = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert rep.count("## Rà soát độc lập") == 1 and "(chưa có)" not in rep and "**S02** (NẶNG)" in rep
    assert json.loads((tmp_path / "review.json").read_text(encoding="utf-8"))["reviewer"] == "codex"
    assert rr.write(tmp_path, {"issues": [], "summary": "Ổn."}, "subagent") == 0


def test_review_extract_rejects_garbage():
    with pytest.raises(ValueError):
        rr.extract("không có json")
