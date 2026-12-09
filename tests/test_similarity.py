import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import similarity  # noqa: E402


def _job(tmp_path: Path, src: str, script: str) -> Path:
    (tmp_path / "transcript.json").write_text(
        json.dumps({"segments": [{"text": src}]}, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "script.vi.md").write_text(script, encoding="utf-8")
    return tmp_path


def test_identical_is_100(tmp_path, capsys):
    job = _job(tmp_path, "Bước 1 là nối code với model.", "[I01] Bước 1 là nối code với model.\n")
    assert similarity.main(["--job", str(job)]) == 0
    assert "GIỐNG GỐC 100.0%" in capsys.readouterr().out


def test_paraphrase_lower_and_against(tmp_path, capsys):
    job = _job(tmp_path, "Bước 1 là nối code với model.", "[I01] Bước 1, ta nối code vào model nhé.\n")
    old = tmp_path / "old.md"
    old.write_text("[I01] Bước 1 là nối code với model.\n", encoding="utf-8")
    similarity.main(["--job", str(job), "--against", str(old)])
    out = capsys.readouterr().out
    pct = float(out.split("GIỐNG GỐC ")[1].split("%")[0])
    assert 40 < pct < 100
    assert "GIỐNG old.md" in out
