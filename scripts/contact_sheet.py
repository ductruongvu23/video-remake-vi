"""Ghép nhiều ảnh khung thành BẢNG GỘP (mỗi ô có nhãn cảnh) để agent/người rà xem một lần thay vì mở từng ảnh.

    python scripts/contact_sheet.py --out JOB/stills/v1-sheet --aspect 9:16 --img a.png::S01 --img b.png::S02 ...
    → JOB/stills/v1-sheet-1.jpg, -2.jpg … (9:16: 3×2 ô; 16:9: 2×3 ô; 1:1: 3×2 ô)

Bảng đủ để thấy bố cục, chữ tràn, chữ lạ, phụ đề đè; cần soi chữ nhỏ thì mở ảnh lẻ của cảnh đó.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

LAYOUT = {"9:16": (3, 2, 480), "16:9": (2, 3, 800), "1:1": (3, 2, 520)}  # cột, hàng, rộng ô (px)
DENSE = {"9:16": (4, 2, 384), "16:9": (3, 4, 512), "1:1": (4, 3, 384)}  # cỡ ~1568 px: không bị thu nhỏ khi agent mở ảnh
GAP = 8


def _font(size: int):
    for name in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def make_sheets(items: list[tuple[Path, str]], out_base: Path, aspect: str = "9:16", dense: bool = False) -> list[Path]:
    table = DENSE if dense else LAYOUT
    cols, rows, cw = table.get(aspect, table["9:16"])
    items = [(Path(p), lab) for p, lab in items if Path(p).exists()]
    if not items:
        return []
    with Image.open(items[0][0]) as im0:
        ch = round(cw * im0.height / im0.width)
    per = cols * rows
    font = _font(max(18, cw // 16))
    out_base.parent.mkdir(parents=True, exist_ok=True)
    for old in out_base.parent.glob(out_base.name + "-*.jpg"):
        old.unlink()
    outs = []
    for k in range(0, len(items), per):
        chunk = items[k:k + per]
        r = (len(chunk) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * cw + (cols + 1) * GAP, r * ch + (r + 1) * GAP), (255, 255, 255))
        d = ImageDraw.Draw(sheet)
        for i, (p, lab) in enumerate(chunk):
            x, y = GAP + (i % cols) * (cw + GAP), GAP + (i // cols) * (ch + GAP)
            with Image.open(p) as im:
                sheet.paste(im.convert("RGB").resize((cw, ch), Image.LANCZOS), (x, y))
            tw = d.textlength(lab, font=font)
            pad = 6
            d.rectangle((x, y, x + tw + 2 * pad, y + font.size + 2 * pad), fill=(255, 213, 0))
            d.text((x + pad, y + pad), lab, fill=(0, 0, 0), font=font)
        out = out_base.parent / f"{out_base.name}-{k // per + 1}.jpg"
        sheet.save(out, quality=88)
        outs.append(out)
    return outs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--aspect", default="9:16")
    ap.add_argument("--dense", action="store_true", help="nhiều ô hơn mỗi bảng (ít ảnh, ít token)")
    ap.add_argument("--img", action="append", default=[], help="đường_dẫn::nhãn")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    items = []
    for s in a.img:
        p, _, lab = s.rpartition("::") if "::" in s else (s, "", Path(s).stem)
        items.append((Path(p), lab))
    outs = make_sheets(items, a.out, a.aspect, a.dense)
    for o in outs:
        print(f"BẢNG: {o}")
    return 0 if outs else 1


if __name__ == "__main__":
    sys.exit(main())
