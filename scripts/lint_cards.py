"""Dò chữ còn sót trong bản sao demo sau khi sửa (compose mục 5): chữ Anh/không dấu, số liệu không có trong kịch bản,
chữ lặp, thương hiệu shotcraft, ảnh trang mẫu.

    python scripts/lint_cards.py --job JOB

Quét JOB/remotion/src/shots/S*.tsx và cards/** (không quét _fixtures). Chỉ xét chữ HIỂN THỊ:
chuỗi '...' / "..." / `...` và chữ JSX giữa >...<; bỏ qua import, chú thích, giá trị CSS/thuộc tính kỹ thuật.

- Từ Latin ≥ 3 chữ cái hợp lệ khi có trong script.vi.md / ideas.json (tên riêng, tên engine…) hoặc JOB/lint_allow.txt
  (mỗi dòng một từ; thêm chú thích sau dấu #). Dòng mã có `lint-ok` ở chú thích cuối dòng được bỏ qua (ghi lý do).
- Số (kèm %, $, đơn vị) phải có trong kịch bản; số nguyên ≤ 12 đứng riêng (thứ tự, bước) được phép.
Ghi JOB/lint_cards.json. Thoát 0 nếu sạch, 1 nếu còn lỗi.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

VI_CHARS = "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
WORD = re.compile(rf"[A-Za-z{VI_CHARS}{VI_CHARS.upper()}]+")
NUM = re.compile(r"[$€£]?\d[\d.,]*\s*(?:%|[kKmMbB]\b|x\b|×)?")
STR_LIT = re.compile(r"""(['"`])((?:\\.|(?!\1).)*)\1""")
JSX_TEXT = re.compile(r">([^<>{}]*[A-Za-z][^<>{}]*)<")
IMPORT = re.compile(r"""^\s*(import\b|export\s+\*|export\s+\{[^}]*\}\s+from)""")
REL_IMPORT = re.compile(r"""from\s+['"](\.[^'"]+)['"]""")
KEY_BEFORE = re.compile(r"""(\w+)\s*(?::|=)\s*\{?\s*$""")
# BRAND.font / ink / paper / amber… chỉ là phông và màu; thương hiệu là logo và tên.
BRAND = re.compile(r"ShotcraftMark|ShotcraftWordmark|MARK_PATHS|\bBRAND\.(?:name|short|repo|tagline\w*|url)\b|video-shotcraft")

# Khoá/thuộc tính mang giá trị kỹ thuật, không phải chữ hiển thị.
NON_TEXT_KEYS = {
    "fontFamily", "font", "color", "background", "backgroundColor", "backgroundImage", "backgroundSize", "transform",
    "transformOrigin", "transition", "display", "position", "textAlign", "fontWeight", "fontStyle", "border",
    "borderColor", "borderRadius", "borderTop", "borderBottom", "borderLeft", "borderRight", "boxShadow", "filter",
    "backdropFilter", "mixBlendMode", "justifyContent", "alignItems", "alignSelf", "flexDirection", "flexWrap",
    "whiteSpace", "overflow", "textTransform", "letterSpacing", "objectFit", "cursor", "pointerEvents", "src", "href",
    "d", "fill", "stroke", "strokeLinecap", "strokeLinejoin", "viewBox", "id", "key", "className", "clipPath", "mask",
    "maskImage", "WebkitMaskImage", "textShadow", "outline", "gridTemplateColumns", "gridTemplateRows", "width",
    "height", "margin", "padding", "inset", "top", "left", "right", "bottom", "zIndex", "opacity", "visibility",
    "fontVariantNumeric", "fontFeatureSettings", "lineHeight", "textDecoration", "verticalAlign", "boxSizing",
    "willChange", "perspective", "transformStyle", "backfaceVisibility", "easing", "type", "variant", "mode", "kind",
    "icon", "shape", "anchor", "align", "side", "dir", "direction", "ease", "blend", "gradientUnits", "fillRule",
    "clipRule", "textAnchor", "dominantBaseline", "preserveAspectRatio", "xmlns", "fontSize", "rel", "target",
    "accent", "ink", "bg", "tone", "palette", "theme", "stage", "layout", "staticFile", "file", "path", "url", "image",
    "img", "texture", "sound", "audio", "spring", "config", "unit", "format", "locale",
}
CSS_VALUE = re.compile(
    r"^(?:#[0-9a-f]{3,8}|rgba?\(|hsla?\(|var\(|calc\(|url\(|(?:repeating-)?(?:linear|radial|conic)-gradient|"
    r"cubic-bezier|translate|scale|rotate|blur\(|drop-shadow|inset\b|oklch\(|oklab\(|color-mix\(|\d|-\d|\.\d)", re.I)
CODE_TOKEN = re.compile(r"^[\w.\-/:#@]+$")  # một token không dấu cách: tên lớp, khoá, đường dẫn…
# Từ tiếng Việt không dấu hay gặp trong nhãn (chuỗi toàn không dấu, vd. "HAI CON", "THEO TIN").
VI_PLAIN = set("""hai ba bon sau tam chin muoi mot con cho cung theo sau khi nhau tin xin chao the thi tai vao ra len
xuong nay kia hay con nhung tren trong ngoai giua bang qua lai van nam sao gio phan tang top hang""".split())
SVG_PATH = re.compile(r"^[Mm][\d\s.,\-MmLlHhVvCcSsQqTtAaZz]*$")
CJK = re.compile(r"[぀-ヿ㐀-鿿가-힯]+")


def vocab(job: Path) -> tuple[set[str], set[str], str]:
    texts = []
    for n in ("script.vi.md", "ideas.json", "asr_corrections.json"):
        p = job / n
        if p.exists():
            texts.append(p.read_text(encoding="utf-8"))
    allow = job / "lint_allow.txt"
    if allow.exists():
        texts += [ln.split("#", 1)[0] for ln in allow.read_text(encoding="utf-8").splitlines()]
    blob = "\n".join(texts)
    words = {w.lower() for w in WORD.findall(blob)}
    nums = {_numkey(m.group(0)) for m in NUM.finditer(blob)}
    return words, nums, re.sub(r"\s+", " ", blob.lower())


def _numkey(s: str) -> str:
    return re.sub(r"[^\d]", "", s).lstrip("0") or "0"


def files_to_scan(shots_dir: Path, shots: set[str] | None = None) -> list[Path]:
    """Cảnh S*.tsx và các file trong cards/** mà cảnh thực sự import (lần theo import tương đối) — file của kiểu
    không dùng trong thẻ nhiều kiểu bị bỏ qua. _fixtures không quét (thư viện dùng chung); chữ/thương hiệu lấy từ
    _fixtures vào cảnh bị bắt qua chỗ dùng (BRAND.*, ShotcraftMark…) trong cards/."""
    cards = (shots_dir / "cards").resolve()
    seen: set[Path] = set()
    todo = [p.resolve() for p in shots_dir.glob("S*.tsx") if shots is None or p.stem in shots]
    while todo:
        f = todo.pop()
        if f in seen or not f.exists():
            continue
        seen.add(f)
        for m in REL_IMPORT.finditer(f.read_text(encoding="utf-8", errors="ignore")):
            base = (f.parent / m.group(1)).resolve()
            for cand in (base.with_suffix(".tsx"), base.with_suffix(".ts"), base / "index.tsx", base / "index.ts",
                         base if base.suffix in (".tsx", ".ts") else None):
                if cand is not None and cand.is_file() and cards in cand.parents:
                    todo.append(cand)
                    break
    return sorted(seen)


def _strip_comment(line: str) -> str:
    # bỏ /* … */ trên cùng dòng và // chú thích (không đụng tới // trong chuỗi)
    line = re.sub(r"\{?/\*.*?\*/\}?", "", line)
    if line.lstrip().startswith(("/*", "*", "{/*")):
        return ""
    out, q = [], None
    i = 0
    while i < len(line):
        ch = line[i]
        if q:
            out.append(ch)
            if ch == "\\" and i + 1 < len(line):
                out.append(line[i + 1]); i += 2; continue
            if ch == q:
                q = None
        elif ch in "'\"`":
            q = ch; out.append(ch)
        elif line.startswith("//", i):
            break
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def candidates(line: str) -> list[str]:
    code = _strip_comment(line)
    if IMPORT.match(code) or code.strip().startswith(("*", "/*")):
        return []
    out = []
    for m in STR_LIT.finditer(code):
        s = m.group(2)
        if "${" in s or not re.search(r"[A-Za-z0-9]", s):
            continue
        k = KEY_BEFORE.search(code[:m.start()])
        if k and k.group(1) in NON_TEXT_KEYS:
            continue
        st = s.strip()
        if CSS_VALUE.match(st) or (CODE_TOKEN.match(st) and not re.search(r"\d", st)
                                   and (st == st.lower() or re.search(r"[a-z][A-Z]", st))):
            continue
        if re.search(r"sans-serif|monospace|\bserif\b|Be Vietnam Pro|\.(png|jpe?g|svg|webp|mp4|wav|json)\b", st):
            continue
        if SVG_PATH.match(st) or re.fullmatch(r"#?[0-9A-Fa-f]{3,8}", st):   # đường SVG, mã màu hex
            continue
        out.append(s)
    for m in JSX_TEXT.finditer(code):
        t = m.group(1).strip()
        if t and not re.search(r"&&|\|\||=|;|[()\[\]]", t) and not re.fullmatch(r"[\w$]+(?:\.[\w$]+)+", t):   # so sánh a < b … c > d trong biểu thức, không phải chữ
            out.append(t)
    return out


def lint_text(s: str, words: set[str], nums: set[str], script: str = "") -> list[tuple[str, str]]:
    found = []
    if CJK.search(s):
        found.append(("CHU_LA", f"chữ Trung/Nhật/Hàn: {CJK.search(s).group(0)}"))
    s = s.replace("\\n", " ").replace("\\t", " ")
    # Chuỗi đã có dấu tiếng Việt → các từ không dấu trong đó (khi, theo, sau…) là tiếng Việt; chỉ soi chuỗi không dấu.
    has_vi = any(ch in VI_CHARS for ch in s.lower())
    foreign = [] if has_vi else [w for w in WORD.findall(s)
                                 if len(w) >= 3 and w.isascii() and w.lower() not in words | VI_PLAIN]
    if foreign:
        found.append(("CHU_LA", f"từ không có trong kịch bản: {', '.join(dict.fromkeys(foreign))}"))
    for m in NUM.finditer(s):
        tok = m.group(0).strip()
        k = _numkey(tok)
        plain_small = re.fullmatch(r"\d{1,2}", tok) and int(tok) <= 12
        if not plain_small and k not in nums:
            found.append(("SO_LIEU", f"số '{tok}' không có trong kịch bản"))
    rep = re.search(rf"\b([\w{VI_CHARS}]+(?:\s+[\w{VI_CHARS}]+){{0,2}})\s+\1\b", s, re.I)
    # Từ láy có trong kịch bản ("song song", "dần dần"…) là hợp lệ; "Phân Phân tích" thì không.
    if rep and re.sub(r"\s+", " ", rep.group(0).lower()) in script:
        rep = None
    if rep:
        found.append(("LAP_CHU", f"chữ lặp '{rep.group(0)}'"))
    return found


def lint(job: Path, shots: set[str] | None = None) -> list[dict]:
    shots_dir = job / "remotion" / "src" / "shots"
    words, nums, script = vocab(job)
    issues = []
    for f in files_to_scan(shots_dir, shots):
        rel = f.relative_to(shots_dir.resolve()).as_posix()
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if "lint-ok" in line:
                continue
            code = _strip_comment(line)
            if BRAND.search(code) and not IMPORT.match(code):
                issues.append({"file": rel, "line": n, "code": "THUONG_HIEU", "detail": code.strip()[:100]})
            if "textures/live" in code:
                issues.append({"file": rel, "line": n, "code": "ANH_MAU",
                               "detail": "ảnh trang mẫu (chữ Anh/thương hiệu) — thay bằng component tự vẽ"})
            for s in candidates(line):
                for c, d in lint_text(s, words, nums, script):
                    issues.append({"file": rel, "line": n, "code": c, "detail": f"{d} · «{s.strip()[:70]}»"})
    return issues


def parse_shots(spec: str) -> set[str]:
    """S01,S03 hoặc S01-S08 → {'S01', ...}."""
    out: set[str] = set()
    for part in spec.split(','):
        part = part.strip()
        if m := re.fullmatch(r'S(\d+)-S?(\d+)', part):
            w = len(m.group(1))
            out |= {f'S{i:0{w}d}' for i in range(int(m.group(1)), int(m.group(2)) + 1)}
        elif part:
            out.add(part)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", type=Path, required=True)
    ap.add_argument("--shots", help="chỉ quét các cảnh này (vd. S01,S02 hoặc S01-S08) và thẻ chúng import")
    ap.add_argument("--max", type=int, default=40, help="in tối đa N dòng (đủ cả trong lint_cards.json)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    job = a.job.resolve()
    if not (job / "remotion" / "src" / "shots").exists():
        raise SystemExit("Chưa có dự án Remotion — chạy new_project.py và import_card.py trước.")
    shots = parse_shots(a.shots) if a.shots else None
    issues = lint(job, shots)
    if shots is None:  # lint_cards.json là kết quả của cả job (vremake_cli done --step shotlist đọc lại lint)
        (job / "lint_cards.json").write_text(json.dumps({"ok": not issues, "issues": issues}, ensure_ascii=False,
                                                        indent=2), encoding="utf-8")
    for i in issues[:a.max]:
        print(f"[{i['code']}] {i['file']}:{i['line']} {i['detail']}")
    if len(issues) > a.max:
        print(f"… còn {len(issues) - a.max} dòng (xem lint_cards.json hoặc --max)")
    print("SẠCH" if not issues else f"CÒN {len(issues)} chỗ — sửa, hoặc thêm từ hợp lệ vào lint_allow.txt / `// lint-ok: lý do`")
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())
