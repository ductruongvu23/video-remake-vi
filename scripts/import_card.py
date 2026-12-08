"""Chép demo TSX chính xác của một thẻ video-shotcraft vào dự án Remotion của job và tạo cảnh bọc.

    python scripts/import_card.py --job JOB --card CARD_NAME --shot S01 [--headline "..."]
    python scripts/import_card.py --job JOB --all [--headlines JOB/headlines.json]   # cả lô, mỗi cảnh một dòng
    python scripts/import_card.py --job JOB --register        # chỉ dựng lại src/shots/index.ts

- Demo + toàn bộ demos/_fixtures (và _textures nếu demo dùng) → JOB/remotion/src/shots/{cards/<card>,_fixtures,_textures}.
- `from 'remotion'` trong các file chép về → `_shim` (demo thấy 30 fps, 1920×1080; tự tăng tốc nếu dài hơn cảnh).
- Tạo JOB/remotion/src/shots/<shot>.tsx (nếu chưa có) bọc demo trong <DemoStage>, rồi đăng ký mọi S*.tsx vào index.ts.
- In cảnh báo: chữ cứng trong demo cần thay tiếng Việt, logo/tên video-shotcraft cần bỏ.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vremake import config  # noqa: E402

REMOTION_IMPORT = re.compile(r"""from\s+(['"])remotion\1""")


# Chuỗi font kết thúc bằng sans-serif → đặt Be Vietnam Pro (đã nạp bởi Subtitles) lên đầu để dấu tiếng Việt đều nét.
SANS_STACK = re.compile(r"""'((?:(?!Be Vietnam Pro)[^'\n])*?\bsans-serif)'""")


# CSS `font` rút gọn: "[style] [weight] size[/line-height] family-list" — font phải chèn SAU cỡ chữ.
FONT_SHORTHAND = re.compile(r"^((?:[\w.-]+\s+)*?[\d.]+(?:px|em|rem|pt|%)(?:/[\w.]+)?\s+)(.*)$")


def _prefix_font(m: re.Match) -> str:
    body = m.group(1)
    sh = FONT_SHORTHAND.match(body)
    if sh:
        return f"'{sh.group(1)}\"Be Vietnam Pro\", {sh.group(2)}'"
    return "'\"Be Vietnam Pro\", " + body + "'"


# Chuỗi font kết thúc bằng monospace → "JetBrains Mono" (DemoStage nạp bản tiếng Việt) lên đầu,
# vì Menlo/SF Mono/Courier thiếu dấu móc Ư/Ơ ('mượt' → 'murot').
MONO_STACK = re.compile(r"""(['"])((?:(?!\1)[^\n])*?\bmonospace)\1""")
JB = re.compile(r"""\s*(?:"JetBrains Mono"|'JetBrains Mono'|JetBrains Mono)\s*,""")


def _prefix_mono(m: re.Match) -> str:
    q, body = m.group(1), m.group(2)
    inner = "'" if q == '"' else '"'
    if body.lstrip().startswith(f"{inner}JetBrains Mono{inner}"):
        return m.group(0)
    sh = FONT_SHORTHAND.match(body)
    head, fam = (sh.group(1), sh.group(2)) if sh else ("", body)
    fam = JB.sub("", fam).lstrip()
    return f"{q}{head}{inner}JetBrains Mono{inner}, {fam}{q}"


def _rewrite_remotion(path: Path, shim_rel: str) -> None:
    txt = path.read_text(encoding="utf-8")
    new = REMOTION_IMPORT.sub(f"from '{shim_rel}'", txt)
    new = SANS_STACK.sub(_prefix_font, new)
    new = MONO_STACK.sub(_prefix_mono, new)
    if new != txt:
        path.write_text(new, encoding="utf-8")


def card_source(sc: Path, card: str) -> tuple[Path, Path]:
    """Trả (file thẻ .md, thư mục demo) theo mục 参考实现 của thẻ."""
    lib = json.loads((sc / "gallery" / "api" / "library.json").read_text(encoding="utf-8"))
    entry = next((c for c in lib["cards"] if c["name"] == card), None)
    if entry is None:
        raise SystemExit(f"Không có thẻ '{card}' trong library.json")
    md = sc / entry["source"]
    text = md.read_text(encoding="utf-8")
    m = re.search(r"##\s*参考实现\s*\n+\s*`?(demos/[^\s`（(]+)", text)
    if not m:
        raise SystemExit(f"Thẻ {card}: không thấy mục 参考实现 trỏ tới demos/")
    demo = sc / m.group(1).rstrip("/")
    if demo.is_file():
        demo = demo.parent
    if not demo.exists():
        raise SystemExit(f"Thẻ {card}: không thấy thư mục demo {demo}")
    return md, demo


def _copy_tree(src: Path, dst: Path) -> list[Path]:
    out = []
    for p in src.rglob("*"):
        if p.is_file() and p.suffix in (".tsx", ".ts", ".json", ".png", ".jpg", ".svg", ".webp", ".css"):
            t = dst / p.relative_to(src)
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, t)
            out.append(t)
    return out


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _component_of(f: Path) -> tuple[str, str | None] | None:
    t = f.read_text(encoding="utf-8")
    m = re.search(r"export\s+const\s+([A-Z]\w*)\s*:\s*React\.FC", t) or \
        re.search(r"export\s+(?:const|function)\s+([A-Z]\w*)", t)
    if not m:
        return None
    d = re.search(r"export\s+const\s+(\w+_DURATION)\s*=", t)
    return m.group(1), d.group(1) if d else None


def component_files(demo_files: list[Path]) -> list[Path]:
    """File .tsx ở cấp gốc của thư mục demo có export component (thẻ nhiều kiểu: mỗi kiểu một file)."""
    tsx = [f for f in demo_files if f.suffix == ".tsx"]
    top = min((len(f.parts) for f in tsx), default=0)
    return sorted((f for f in tsx if len(f.parts) == top and _component_of(f)), key=lambda p: p.name)


def file_for_style(demo_files: list[Path], style: str | None) -> Path | None:
    """Chọn file component khớp style_key. None nếu thẻ chỉ có một component hoặc không đoán chắc được."""
    comps = component_files(demo_files)
    if len(comps) <= 1 or not style:
        return comps[0] if len(comps) == 1 else None
    k = _norm(style)
    exact = [f for f in comps if _norm(f.stem) == k]
    if exact:
        return exact[0]
    contains = [f for f in comps if k in _norm(f.stem) or _norm(f.stem) in k]
    if len(contains) == 1:
        return contains[0]
    toks = [t for t in re.split(r"[^a-z0-9]+", style.lower()) if len(t) > 2]
    scored = sorted(((sum(t in _norm(f.stem) for t in toks), f) for f in comps), key=lambda x: -x[0])
    if scored and scored[0][0] > 0 and (len(scored) == 1 or scored[0][0] > scored[1][0]):
        return scored[0][1]
    return None


def _main_component(files: list[Path], style: str | None = None) -> tuple[Path, str, str | None]:
    comps = component_files(files)
    if len(comps) > 1:
        f = file_for_style(files, style)
        if f is None:
            names = ", ".join(p.stem for p in comps)
            raise SystemExit(f"Thẻ có nhiều kiểu ({names}) mà style '{style}' không khớp file nào — "
                             f"sửa style_key trong shotlist.json hoặc truyền --style <tên file, vd. {comps[0].stem}>")
        c = _component_of(f)
        return f, c[0], c[1]
    for f in sorted(files, key=lambda p: (p.suffix != ".tsx", len(p.name))):
        if f.suffix != ".tsx":
            continue
        c = _component_of(f)
        if c:
            return f, c[0], c[1]
    raise SystemExit("Không tìm thấy component export trong demo")


def shot_style(job: Path, shot: str) -> str | None:
    p = job / "shotlist.json"
    if not p.exists():
        return None
    for s in json.loads(p.read_text(encoding="utf-8")).get("shots", []):
        if s.get("id") == shot:
            return s.get("style_key")
    return None


def register(shots_dir: Path) -> list[str]:
    ids = sorted(p.stem for p in shots_dir.glob("S*.tsx") if re.fullmatch(r"S\d+[A-Za-z0-9_]*", p.stem))
    lines = ["import type React from 'react';", "import type { ShotProps } from '../types';"]
    lines += [f"import {{ {i} }} from './{i}';" for i in ids]
    lines += ["", "export const SHOTS: Record<string, React.FC<ShotProps>> = {",
              *[f"  {i}," for i in ids], "};", ""]
    (shots_dir / "index.ts").write_text("\n".join(lines), encoding="utf-8")
    return ids


def warnings_for(files: list[Path]) -> list[str]:
    w = []
    for f in files:
        if f.suffix != ".tsx":
            continue
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            s = line.strip()
            if s.startswith("//"):
                continue
            if re.search(r"ShotcraftMark|BRAND\.|video-shotcraft", s):
                w.append(f"{f.name}:{n} BỎ thương hiệu shotcraft: {s[:90]}")
            elif re.search(r"""(?:=|:|\[|,)\s*['"`][^'"`]*[A-Za-z]{3,}[^'"`]*\s[^'"`]*['"`]""", s) and "import" not in s \
                    and not re.search(r"(rgba?|linear-gradient|radial-gradient|translate|scale|blur|solid|inset|px|ellipse|circle|cubic)", s):
                w.append(f"{f.name}:{n} chữ cứng → thay tiếng Việt: {s[:90]}")
    return w


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", type=Path, required=True)
    ap.add_argument("--card")
    ap.add_argument("--shot")
    ap.add_argument("--headline", default="")
    ap.add_argument("--style", help="style_key (mặc định lấy từ shotlist.json của cảnh); thẻ nhiều kiểu → chọn đúng file component")
    ap.add_argument("--register", action="store_true")
    ap.add_argument("--all", action="store_true",
                    help="nhập mọi cảnh card chưa có shots/<id>.tsx theo shotlist.json (headline lấy từ headlines.json)")
    ap.add_argument("--headlines", type=Path, help='JSON {"S01": "tiêu đề", ...} (mặc định JOB/headlines.json)')
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    shots_dir = a.job.resolve() / "remotion" / "src" / "shots"
    if not shots_dir.exists():
        raise SystemExit("Chưa có dự án Remotion — chạy new_project.py trước.")
    if a.register:
        print("Đã đăng ký:", ", ".join(register(shots_dir)))
        return 0
    if a.all:
        return import_all(a.job.resolve(), shots_dir, a.headlines)
    if not (a.card and a.shot):
        raise SystemExit("Cần --card và --shot (hoặc --all)")
    return import_one(a, shots_dir)


def import_all(job: Path, shots_dir: Path, headlines: Path | None) -> int:
    """Nhập mọi cảnh card CHƯA có shots/<id>.tsx trong một lệnh. In một dòng mỗi cảnh; chi tiết vào JOB/import-cards.log."""
    import contextlib
    import io
    from types import SimpleNamespace
    sl = json.loads((job / "shotlist.json").read_text(encoding="utf-8"))
    hp = headlines or job / "headlines.json"
    hl = json.loads(hp.read_text(encoding="utf-8")) if hp.exists() else {}
    log, bad, done = [], 0, 0
    for s in sl["shots"]:
        if s["kind"] != "card" or (shots_dir / f"{s['id']}.tsx").exists():
            continue
        h = hl.get(s["id"], "")
        h = h.get("headline", "") if isinstance(h, dict) else h
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                import_one(SimpleNamespace(job=job, card=s["card"], shot=s["id"], headline=h, style=None), shots_dir)
            warn = sum(1 for x in buf.getvalue().splitlines() if x.lstrip().startswith("!"))
            print(f"OK {s['id']} ← {s['card']}" + (f" · {warn} cảnh báo" if warn else "") + ("" if h else " · chưa có headline"))
            done += 1
        except (SystemExit, Exception) as e:  # noqa: BLE001 — báo từng cảnh, không dừng cả lô
            bad += 1
            print(f"LỖI {s['id']} ← {s['card']}: {str(e)[:160]}")
        log.append(f"===== {s['id']} ← {s['card']}\n{buf.getvalue()}")
    (job / "import-cards.log").write_text("\n".join(log), encoding="utf-8")
    print(f"Nhập {done} cảnh, lỗi {bad}. Chi tiết (cảnh báo chữ cứng, DesignStage…): {job / 'import-cards.log'}")
    return 1 if bad else 0


def import_one(a, shots_dir: Path) -> int:
    sc = config.shotcraft_dir()
    md, demo = card_source(sc, a.card)
    fx_dst = shots_dir / "_fixtures"
    for name in ("_fixtures", "_textures"):
        src = sc / "demos" / name
        if src.exists() and not (shots_dir / name).exists():
            for f in _copy_tree(src, shots_dir / name):
                if f.suffix in (".tsx", ".ts"):
                    _rewrite_remotion(f, "../_shim")
    dst = shots_dir / "cards" / a.card
    files = _copy_tree(demo, dst)
    for f in files:
        if f.suffix in (".tsx", ".ts"):
            depth = len(f.relative_to(shots_dir).parts) - 1
            _rewrite_remotion(f, "/".join([".."] * depth) + "/_shim")
    # Demo dùng staticFile('textures/live/...') → chép ảnh trang mẫu vào public/ (README của demos yêu cầu).
    if any("textures/live" in f.read_text(encoding="utf-8", errors="ignore")
           for f in files if f.suffix in (".tsx", ".ts")):
        tex_src, pub = sc / "demos" / "_textures", a.job.resolve() / "remotion" / "public" / "textures" / "live"
        if tex_src.exists():
            pub.mkdir(parents=True, exist_ok=True)
            for f in tex_src.iterdir():
                if f.is_file() and not (pub / f.name).exists():
                    shutil.copy2(f, pub / f.name)
            print(f"   ảnh trang mẫu → {pub.relative_to(a.job.resolve()).as_posix()} (thay bằng ảnh của video nếu cần)")
    style = a.style or shot_style(a.job.resolve(), a.shot)
    main_file, comp, dur_const = _main_component(files, style)
    rel_import = "./" + main_file.relative_to(shots_dir).with_suffix("").as_posix()
    wrapper = shots_dir / f"{a.shot}.tsx"
    if wrapper.exists() and f"from '{rel_import}'" not in wrapper.read_text(encoding="utf-8"):
        print(f"   ! {wrapper.name} đã có nhưng không import {rel_import} (kiểu '{style}') — "
              f"xoá {wrapper.name} rồi chạy lại để tạo cảnh bọc đúng kiểu")
    if not wrapper.exists():
        dur_import = f", {dur_const}" if dur_const else ""
        wrapper.write_text(f"""import React from 'react';
import {{ DemoStage }} from './DemoStage';
import {{ {comp}{dur_import} }} from '{rel_import}';
import type {{ ShotProps }} from '../types';

// Thẻ: {a.card} — đọc toàn văn {md.relative_to(sc).as_posix()} trước khi chỉnh.
export const {a.shot}: React.FC<ShotProps> = (p) => (
  <DemoStage {{...p}} demoFrames={{{dur_const or 'undefined'}}} headline={json.dumps(a.headline, ensure_ascii=False)}>
    <{comp} />
  </DemoStage>
);
""", encoding="utf-8")
    ids = register(shots_dir)
    print(f"OK {a.card} → {dst.relative_to(a.job.resolve()).as_posix()} · cảnh {a.shot} · component {comp}"
          f"{f' (kiểu {style})' if style else ''} · độ dài demo {dur_const or '?'}")
    if any("DesignStage" in f.read_text(encoding="utf-8", errors="ignore") for f in files if f.suffix == ".tsx"):
        print("   ! demo dùng <DesignStage> (khung 480×270 phóng 4×): chữ/khối chèn THÊM vào bên trong phải tính theo"
              " hệ 480×270 (cỡ chữ ÷ 4), hoặc đặt ngoài DesignStage — xem compose SKILL.md mục 5.4")
    print(f"   thẻ: {md}")
    print(f"   sổ cảnh: {', '.join(ids)}")
    for w in warnings_for([f for f in files]):
        print("   ! " + w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
