"""Giao việc dựng cảnh (compose mục 5–6) cho PHIÊN CON theo lô — phiên chính không phải đọc mã từng thẻ.

LỐI NHANH (mặc định, xem compose SKILL.md):
    python scripts/compose_batch.py --job JOB --shots S01-S09 --pack      # ghi JOB/packs/S01-S09.md (plan_shots --build tự gọi)
    python scripts/compose_batch.py --job JOB --shots S01-S09 --check     # đăng ký cảnh + dò chữ + tsc + ảnh 2 mốc, in gọn

LỐI SỬA BẢN SAO DEMO (tốn ~8 lần token, chỉ khi người dùng đòi đúng nguyên demo của thẻ):

    python scripts/compose_batch.py --job JOB --split [--size 8]           # gợi ý chia lô: S01-S08, S09-S16…
    python scripts/compose_batch.py --job JOB --shots S01-S08 --print-prompt > JOB/batch-S01-S08.prompt.md  # cho subagent
    python scripts/compose_batch.py --job JOB --shots S01-S08 --run [--runner auto|codex|claude]  # tự mở phiên con

Vì sao: mỗi lệnh agent chạy đều đọc lại toàn bộ ngữ cảnh. Sửa 40–50 cảnh trong một phiên làm ngữ cảnh phình tới
~400k token và bị đọc lại hàng trăm lần. Mỗi phiên con bắt đầu gọn (~30k), sửa xong một lô rồi chỉ trả vài dòng.
Phiên con chỉ được sửa shots/<cảnh>.tsx và thư mục thẻ cảnh đó import — các lô không đụng file của nhau.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vremake import config  # noqa: E402
from lint_cards import parse_shots  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT = 3600


def _py() -> str:
    return sys.executable


def card_dirs(shots_dir: Path, sid: str) -> list[str]:
    f = shots_dir / f"{sid}.tsx"
    if not f.exists():
        return []
    return sorted(set(re.findall(r"""from\s+['"]\./cards/([^/'"]+)""", f.read_text(encoding="utf-8"))))


def split(job: Path, size: int) -> list[str]:
    sl = json.loads((job / "shotlist.json").read_text(encoding="utf-8"))
    ids = [s["id"] for s in sl["shots"] if s["kind"] == "card"]
    out = []
    for k in range(0, len(ids), size):
        part = ids[k:k + size]
        out.append(part[0] if len(part) == 1 else f"{part[0]}-{part[-1]}" if _contiguous(part) else ",".join(part))
    return out


def _contiguous(ids: list[str]) -> bool:
    nums = [int(re.sub(r"\D", "", i) or -1) for i in ids]
    return all(b == a + 1 for a, b in zip(nums, nums[1:])) and all(re.fullmatch(r"S\d+", i) for i in ids)


def build_prompt(job: Path, shots: set[str]) -> str:
    sl = json.loads((job / "shotlist.json").read_text(encoding="utf-8"))
    sents = json.loads((job / "timing.json").read_text(encoding="utf-8"))["sentences"]
    shots_dir = job / "remotion" / "src" / "shots"
    sc = config.shotcraft_dir()
    rows, own = [], []
    for s in sl["shots"]:
        if s["id"] not in shots:
            continue
        words = " ".join(x["text"] for x in sents if x["end"] > s["start"] and x["start"] < s["end"])
        dirs = card_dirs(shots_dir, s["id"])
        own += [f"remotion/src/shots/{s['id']}.tsx"] + [f"remotion/src/shots/cards/{d}/" for d in dirs]
        md = ""
        if sc and s["card"]:
            try:
                from import_card import card_source
                md = str(card_source(sc, s["card"])[0])
            except (SystemExit, Exception):  # noqa: BLE001
                md = "(không tìm thấy file thẻ)"
        rows.append(f"- **{s['id']}** {s['start']:.1f}–{s['end']:.1f} s ({s['end'] - s['start']:.1f} s) · thẻ `{s['card']}`"
                    f" · style `{s['style_key']}` · ý {', '.join(s['idea_ids'])}\n"
                    f"  lời đọc: «{words}»\n  file thẻ: {md}")
    ids = ",".join(s["id"] for s in sl["shots"] if s["id"] in shots)
    py, j = f'"{_py()}"', f'"{job}"'
    return f"""Bạn là phiên con sửa cảnh cho một video dựng lại bằng tiếng Việt (bộ skill video-remake-vi).
Job: {job}. Tỉ lệ khung: {sl['aspect']}. Bảng màu/font: đọc {job / 'design.md'}.

## Nhiệm vụ
Sửa các cảnh sau cho đúng quy tắc ở {ROOT / 'skills/compose/SKILL.md'} — đọc **mục 5 (các điểm 1–9)** và **mục 6**
trước khi sửa. Mở file thẻ đọc toàn văn trước khi chỉnh cảnh dùng thẻ đó.

{chr(10).join(rows)}

## Chỉ được sửa các file/thư mục này (đường dẫn tương đối với job)
{chr(10).join('- ' + o for o in dict.fromkeys(own))}
Không sửa file khác (shotlist.json, timing.json, cảnh/thẻ của lô khác, src/shots/index.ts, khung Remake…).
Không xoá hay nhập lại thẻ. Cần đổi thẻ → không tự đổi, ghi vào báo cáo.

## Lệnh (chạy ở tiền cảnh, đợi xong)
1. Dò chữ sót tới khi SẠCH: {py} "{ROOT / 'scripts/lint_cards.py'}" --job {j} --shots {ids}
2. Kiểm kiểu: cd "{job / 'remotion'}" ; npx tsc --noEmit   (lỗi ở file của lô khác thì bỏ qua, ghi vào báo cáo)
3. Ảnh tự kiểm: node "{ROOT / 'scripts/render.mjs'}" still --job {j} --shots {ids} --prefix b1
   → XEM các bảng gộp `stills/b1-sheet-*.jpg` (mở ảnh lẻ `stills/b1-<cảnh>.png` khi cần soi chữ nhỏ), sửa, chụp lại
   với --prefix b2 (tối đa 3 lượt).

## Trả lời
Tối đa 12 dòng, mỗi cảnh một dòng: `S01: xong` hoặc `S01: còn <vấn đề ngắn>`; thêm 1 dòng nếu cần phiên chính quyết
(đổi thẻ, gộp cảnh…). Không dán mã, không dán log.
"""


KIT_API = """import { Scene, Box, Txt, Code, Bubble, Wire, Ico, Tag, Lines, Brace, Badge, T, MONO, pr, mix, typed, rnd, tint } from './kit';
- `<Scene {...p} headline="…" kicker="…">{(t, B) => (<>…</>)}</Scene>`: t = GIÂY từ đầu cảnh; B.w×B.h = vùng hình. Scene lo nền, tiêu đề, logo, phụ đề.
- `pr(t, start, dur=0.5, ease='out'|'inOut'|'back'|'lin')` → 0..1. `mix(a,b,p)`. `typed(chuỗi,t,start,cps=30)`. `rnd(i)` ngẫu nhiên cố định.
- `<Box x y w h? v='card'|'plain'|'code'|'ghost'|'soft-accent'|'soft-hot'|'soft-ok'|'soft-bad'|'accent'|'hot'|'ok'|'bad' p from='up'|'down'|'left'|'right'|'scale'|'flip'|'none' size=46 r=26 col align='center'|'start' gap=20 pad=28 style>` khối đặt tuyệt đối, flex hàng ngang (col = dọc).
- `<Txt s c b mono mark={0..1} kind='under'|'strike'|'fill' style>` chữ; mark vẽ gạch chân/gạch bỏ/tô nền.
- `<Code x y w h? title lines={[…]} t start=0.2 cps=45 size=34 hl={chỉ số dòng} hlP p>` cửa sổ mã tự gõ từng dòng (cao ≈ 96 + số dòng×1,6×size; một dòng chứa ≈ (w−56)/(0,6×size) ký tự).
- `<Bubble x? y w side='left'|'right' who p size=44 v>` ô chat (cao ≈ 56 + số dòng×1,3×size, thêm 46 nếu có who).
- `<Wire d="M x y L/C …" p c w=7 arrow dash>` đường nối vẽ dần. `<Badge x y n v='ok'|'bad'|'accent'|'hot' s=92 p>` huy hiệu tròn, x y là TÂM.
- `<Tag v='accent'|'hot'|'ok'|'bad' s=32 n mono>` nhãn nhỏ bo tròn. `<Lines w n=2 h=16 c p seed>` vạch chữ giả cho nội dung tài liệu. `<Brace x y h side='left'|'right' w=12 p>` ngoặc nhọn. `tint(màu, 12)` màu nhạt.
- `<Ico n s=64 c w tile='accent'|'hot'|'ok'|'bad'|'ink'>` (tile = nằm trong ô vuông màu) n: check x user bot doc db bolt search lock clock shield tool chat phone chart gear star box globe warn play key mail code.
- Màu: T.bg ink dim line card accent hot ok bad codeBg codeInk. Chữ trên Box accent/ok/bad tự trắng, trên soft-* tự đậm cùng tông."""

EXAMPLE = """import React from 'react';
import { Scene, Box, Txt, Wire, Ico, Tag, Lines, Badge, T, pr } from './kit';
import type { ShotProps } from '../types';

// Thẻ: row-embed
export const S00: React.FC<ShotProps> = (p) => (
  <Scene {...p} headline="Ép đúng khuôn" kicker="BƯỚC 7">{(t, B) => (
    <>
      {['Mã đơn', 'Lý do'].map((s, i) => (
        <Box key={s} x={0} y={40 + i * 210} w={B.w} h={180} size={60} align="start" p={pr(t, 0.3 + i * 0.35, 0.5, 'back')} from="flip">
          <Ico n="doc" s={96} tile={i ? 'ink' : 'accent'} /><Txt b={800}>{s}</Txt>
          <span style={{ marginLeft: 'auto' }}><Lines w={300} seed={i} p={pr(t, 0.7 + i * 0.35)} /></span>
        </Box>))}
      <Wire d={`M ${B.w / 2} 450 V 580`} p={pr(t, 1.2)} arrow />
      <Box x={60} y={610} w={B.w - 120} h={270} v="soft-ok" col size={66} p={pr(t, 1.6)} from="scale">
        <Tag v="ok" n="code" mono s={34}>code</Tag><Txt b={800}>Kiểm lại lần nữa</Txt></Box>
      <Badge x={B.w - 70} y={615} n="check" v="hot" p={pr(t, 2, 0.4, 'back')} />
    </>)}
  </Scene>
);"""


def phrases(x: dict) -> list[tuple[float, str]]:
    """Cắt câu theo dấu phẩy kèm giờ ước lượng theo số ký tự — để hình khớp từng cụm lời, không chỉ đầu câu."""
    out, pos, n = [], 0, max(1, len(x["text"]))
    for m in re.finditer(r"[^,;:]+[,;:]?\s*", x["text"]):
        if out and len(m.group(0)) < 12:  # cụm quá ngắn → dính vào cụm trước
            out[-1] = (out[-1][0], out[-1][1] + m.group(0))
        else:
            out.append((x["start"] + (x["end"] - x["start"]) * pos / n, m.group(0)))
        pos += len(m.group(0))
    return [(a, t.strip()) for a, t in out]


def write_pack(job: Path, spec: str) -> Path:
    """File đề bài TỰ ĐỦ của một lô: phiên con chỉ đọc đúng file này rồi viết — không mở SKILL.md, design.md, mã demo."""
    ids = parse_shots(spec)
    sl = json.loads((job / "shotlist.json").read_text(encoding="utf-8"))
    sents = json.loads((job / "timing.json").read_text(encoding="utf-8"))["sentences"]
    vp = job / "visuals.json"
    vis = json.loads(vp.read_text(encoding="utf-8")) if vp.exists() else {}
    sc = config.shotcraft_dir()
    lp = sc / "gallery" / "api" / "library.json" if sc else None
    lib = {c["name"]: c for c in json.loads(lp.read_text(encoding="utf-8"))["cards"]} if lp and lp.exists() else {}
    w, h = {"9:16": (1080, 1920), "16:9": (1920, 1080)}.get(sl["aspect"], (1080, 1080))
    bw, bh = (w - 96, 940) if h > w * 1.2 else (w - 240, 620) if w > h * 1.2 else (w - 96, 600)
    rows = []
    for s in (x for x in sl["shots"] if x["id"] in ids):
        c = lib.get(s["card"], {})
        st = next((x for x in c.get("styles", []) if x["key"] == s["style_key"]), {})
        v = vis.get(s["id"], {})
        said = " ".join(f"[{max(0, at - s['start']):.1f}s] {txt}" for x in sents
                        if x["end"] > s["start"] + 0.05 and x["start"] < s["end"] - 0.05 for at, txt in phrases(x))
        rows.append(f"### {s['id']} · dài {s['end'] - s['start']:.1f}s · thẻ {s['card']}\n"
                    f"tiêu đề: {v.get('headline') or '-'} · nhãn: {v.get('kicker') or '-'}\nlời: {said}\n"
                    f"hình: {v.get('visual') or '(tự chọn, minh hoạ đúng lời)'}\nđộng tác: {st.get('description') or c.get('summary', '')}")
    dm = job / "design.md"
    # Dòng "- S05: …" trong design.md là ý hình của từng cảnh (đã có ở trên) → bỏ khỏi gói.
    design = "\n".join(x for x in dm.read_text(encoding="utf-8").splitlines()
                       if not re.match(r"\s*-\s*S\d+\s*:", x)).strip() if dm.exists() else ""
    chk = f'"{_py()}" "{ROOT / "scripts/compose_batch.py"}" --job "{job}" --shots {spec} --check'
    out = job / "packs" / f"{spec.replace(',', '_')}.md"
    art = (ROOT / "skills/compose/nguoi-minh-hoa.md").read_text(encoding="utf-8") if "người minh họa" in design.lower() else ""
    out.parent.mkdir(exist_ok=True)
    out.write_text(f"""# Dựng {len(rows)} cảnh video tiếng Việt, khung {w}×{h}
File này ĐỦ mọi thứ. KHÔNG đọc file nào khác (SKILL.md, design.md, kit.tsx, mã demo, cảnh của lô khác).

## Làm đúng các lượt này (mỗi lượt gọi lại đọc lại toàn bộ ngữ cảnh → ít lượt là rẻ)
1. Trong MỘT tin nhắn: Write tất cả file cảnh `{job / 'remotion' / 'src' / 'shots'}{chr(92) if chr(92) in str(job) else '/'}<id>.tsx`, rồi gọi luôn lệnh kiểm ở cuối tin nhắn đó:
   {chk}
2. Trong MỘT tin nhắn: mở tất cả bảng ảnh mà lệnh kiểm in ra.
3. Có lỗi → MỘT tin nhắn gồm mọi Edit + lệnh kiểm (thêm `--only` các cảnh vừa sửa), rồi xem bảng ảnh. Tối đa 2 vòng sửa.
4. Trả lời ≤ 6 dòng: cảnh nào còn vấn đề gì (không dán mã). Không còn gì thì ghi "xong hết".
Không chạy lệnh nào khác, không in lại file vừa viết, không tạo subagent.

## Quy tắc hình
- Vùng hình {bw}×{bh} (gốc 0,0 ở góc trên trái vùng): lấp gần kín, căn cân, không tràn ra ngoài, không để khối nhỏ lọt thỏm.
- Chữ chính ≥ 48, chữ nhỏ nhất ≥ 30. Tính trước bề ngang: một ký tự đậm ≈ 0,56×size.
- Trau chuốt: khối chính là thẻ `card` có `Ico tile`, nhãn `Tag`, `Lines`; nhấn bằng `soft-*`. Mỗi cảnh TỐI ĐA MỘT khối tô đặc (accent/ok/bad/hot) và nó phải nhỏ hơn 1/5 vùng hình. Không có hộp to chỉ chứa một dòng chữ nhỏ: lấp bằng chi tiết đúng chủ đề hoặc thu hộp lại. Chừa ≥ 24 trong vùng hình phía trên (sát tiêu đề).
- Cùng loại vật → cùng cỡ, thẳng mép, cách đều. Vẽ vật thật (điện thoại, kho dữ liệu hình trụ, phiếu đơn) khi "hình" nhắc tới, đừng thay bằng hộp chữ.
- Vật chính còn chuyển động nhẹ sau khi vào (trôi ±4px, vạch chạy, con trỏ nháy), chữ thì đứng yên.
- Hình minh hoạ đúng lời (sơ đồ, ô chat, cửa sổ mã, phiếu…), không phải chữ bay. Không lặp lại tiêu đề trong hình.
- "động tác" là chuyển động chủ đạo: giữ ý của nó (cách vật vào, biến đổi, nhịp) nhưng thay vật bằng nội dung "hình". Mỗi cảnh khác nhau rõ.
- Vật xuất hiện/được phóng to đúng cụm lời nhắc tới nó (mốc [giây]), không chạy trước lời. Cảnh có một cụm: hiện đủ trước 45% thời lượng. Nhiều cụm: bày khung mờ của cả sơ đồ từ đầu rồi sáng dần theo cụm. Cuối cảnh đứng yên cho đọc.
- Chat: khách luôn bên phải (`side='right'`), agent bên trái. Ngoặc nhọn dùng `<Brace>`, không gõ ký tự ngoặc nhọn cỡ lớn. Nhãn cạnh mũi tên phải nằm trọn trong vùng hình.
- Chữ lấy từ lời. Không bịa số liệu, giá, tên, lệnh, mục ngang hàng mà lời không nêu. Không chữ Anh/Trung ngoài thuật ngữ trong lời.
- Tất định: không Math.random/Date.now/CSS transition. Cảnh gọn: khoảng 25–60 dòng, dùng khối của kit, tự vẽ thêm bằng div/svg khi động tác cần.

## Kit
{KIT_API}

## Ví dụ một file cảnh
```tsx
{EXAMPLE}
```

## Thiết kế chung (màu đã nạp sẵn vào T)
{design or '(theo màu T)'}

{art}
## Các cảnh
{chr(10).join(rows)}
""", encoding="utf-8")
    return out


class _Lock:
    """Khoá file: các lô chạy song song lần lượt chụp ảnh, không mở nhiều trình duyệt cùng lúc."""
    def __init__(self, path: Path, stale: int = 900):
        self.path, self.stale = path, stale

    def __enter__(self):
        import os
        import time
        while True:
            try:
                os.close(os.open(self.path, os.O_CREAT | os.O_EXCL))
                return self
            except (FileExistsError, PermissionError):
                try:
                    if time.time() - self.path.stat().st_mtime > self.stale:
                        self.path.unlink(missing_ok=True)
                except OSError:
                    pass
                time.sleep(1)

    def __exit__(self, *exc):
        self.path.unlink(missing_ok=True)


def own_errors(tsc_out: str, ids: set[str]) -> list[str]:
    """Chỉ giữ lỗi tsc thuộc các cảnh của lô."""
    return [x.strip()[:220] for x in tsc_out.splitlines()
            if (m := re.match(r"src/shots/(S\w+)\.tsx\(", x.strip().replace("\\", "/"))) and m.group(1) in ids]


def check_batch(job: Path, ids: set[str], pos: str = "0.5,0.9", stills: bool = True) -> int:
    """Đăng ký cảnh + dò chữ + tsc + ảnh ở 2 mốc, in kết quả gọn trong một lệnh. stills=False: bỏ phần ảnh."""
    import shutil
    from import_card import register
    from lint_cards import lint
    shots_dir = job / "remotion" / "src" / "shots"
    missing = sorted(i for i in ids if not (shots_dir / f"{i}.tsx").exists())
    if missing:
        print(f"THIẾU FILE: {', '.join(missing)}")
    have = sorted(ids - set(missing))
    if not have:
        return 1
    left = lint(job, set(have))
    print("CHỮ: sạch" if not left else f"CHỮ: {len(left)} chỗ (sửa, hoặc `// lint-ok: lý do` cuối dòng nếu chữ đúng)")
    for i in left[:15]:
        print(f"  {i['file']}:{i['line']} {i['detail']}")
    with _Lock(job / ".check.lock"):
        register(shots_dir)
        npx = shutil.which("npx") or "npx"
        r = subprocess.run([npx, "tsc", "--noEmit"], cwd=job / "remotion", capture_output=True)
        errs = own_errors(r.stdout.decode("utf-8", "replace"), set(have))
        print("KIỂU: sạch" if not errs else f"KIỂU: {len(errs)} lỗi")
        for e in errs[:12]:
            print("  " + e)
        if not stills:
            return 1 if left or errs or missing else 0
        prefix = f"k{have[0]}"
        r = subprocess.run([shutil.which("node") or "node", str(ROOT / "scripts" / "render.mjs"), "still", "--job", str(job),
                            "--shots", ",".join(have), "--pos", pos, "--prefix", prefix, "--dense"], capture_output=True)
    out = r.stdout.decode("utf-8", "replace")
    for line in out.splitlines():
        if line.startswith("BẢNG:"):
            print(line)
    if r.returncode != 0:
        print("ẢNH LỖI: " + " ".join((r.stderr.decode("utf-8", "replace") or out).split())[:700])
    return 1 if left or errs or missing or r.returncode else 0


def finish(job: Path) -> int:
    """Đánh dấu shotlist xong → render → report → ghi đề bài rà soát. Dừng ở bước lỗi đầu tiên, chỉ in phần cuối output."""
    import shutil
    node, cli = shutil.which("node") or "node", str(ROOT / "scripts" / "vremake_cli.py")
    steps = [("đánh dấu cảnh", [_py(), cli, "done", "--job", str(job), "--step", "shotlist"]),
             ("render", [node, str(ROOT / "scripts" / "render.mjs"), "--job", str(job)]),
             ("báo cáo", [_py(), cli, "report", "--job", str(job)]),
             ("đề bài rà soát", [_py(), str(ROOT / "scripts" / "run_review.py"), "--job", str(job), "--print-prompt"])]
    for name, cmd in steps:
        r = subprocess.run(cmd, capture_output=True)
        out, err = r.stdout.decode("utf-8", "replace").strip(), r.stderr.decode("utf-8", "replace").strip()
        if r.returncode:
            print(f"DỪNG ở bước {name}:\n" + (err or out)[-1200:])
            return 1
        if name == "đề bài rà soát":
            (job / "review_prompt.md").write_text(out + "\n", encoding="utf-8")
            out = f"OK {job / 'review_prompt.md'}"
        print(out.splitlines()[-1][:400] if out else f"OK {name}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", type=Path, required=True)
    ap.add_argument("--shots", help="S01-S08 hoặc S01,S03")
    ap.add_argument("--split", action="store_true", help="gợi ý chia lô theo shotlist")
    ap.add_argument("--size", type=int, default=8)
    ap.add_argument("--pack", action="store_true", help="lối nhanh: ghi đề bài tự đủ JOB/packs/<lô>.md")
    ap.add_argument("--check", action="store_true", help="lối nhanh: dò chữ + tsc + ảnh 2 mốc trong một lệnh")
    ap.add_argument("--finish", action="store_true", help="với --check: đạt thì render + report + ghi review_prompt.md")
    ap.add_argument("--only", help="với --check: chỉ các cảnh này, vd. S03,S07")
    ap.add_argument("--print-prompt", action="store_true")
    ap.add_argument("--run", action="store_true", help="mở phiên con mới (codex hoặc claude), được sửa file trong job")
    ap.add_argument("--runner", choices=["auto", "codex", "claude"], default="auto",
                    help="auto: codex trước, rỗng/hết quota thì claude -p (model: VREMAKE_BATCH_MODEL, mặc định sonnet)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    job = a.job.resolve()
    if a.split:
        for b in split(job, a.size):
            print(b)
        return 0
    if not a.shots:
        raise SystemExit("Cần --shots (hoặc --split)")
    if a.pack:
        print(write_pack(job, a.shots))
        return 0
    if a.check:
        rc = check_batch(job, parse_shots(a.only or a.shots), stills=not a.finish)
        return finish(job) if a.finish and rc == 0 else rc
    shots = parse_shots(a.shots)
    prompt = build_prompt(job, shots)
    if a.print_prompt or not a.run:
        print(prompt)
        return 0
    runners = runner_cmds(config.load(), job, a.runner)
    if not runners:
        print("Không có codex/claude để mở phiên con — dùng subagent: --print-prompt rồi giao cho subagent.")
        return 2
    log = job / f"batch-{a.shots.replace(',', '_')}.log"
    parts, rc = [], 1
    for kind, cmd in runners:
        try:
            r = subprocess.run(cmd, input=prompt.encode("utf-8"), capture_output=True, timeout=TIMEOUT, cwd=job)
        except (OSError, subprocess.TimeoutExpired) as e:
            parts.append(f"=== {kind}: {e}")
            continue
        out = r.stdout.decode("utf-8", "replace")
        err = r.stderr.decode("utf-8", "replace")
        parts.append(f"=== {kind} (mã {r.returncode})\n{out}\n--- stderr ---\n{err}")
        if out.strip() and not quota_hit(out + err):
            rc = 0 if r.returncode == 0 else 1
            tail = [x for x in out.strip().splitlines() if x.strip()][-14:]
            print(f"[{kind}]\n" + "\n".join(tail))
            break
        print(f"Phiên con {kind} không chạy được (rỗng/hết quota) — thử lối kế tiếp.")
    log.write_text("\n".join(parts), encoding="utf-8")
    print(f"(log đầy đủ: {log})")
    return rc


_QUOTA = re.compile(r"usage limit|rate limit|quota|exceeded your|credit balance", re.I)


def quota_hit(text: str) -> bool:
    return bool(_QUOTA.search(text[-4000:]))


def runner_cmds(cfg: dict, job: Path, pref: str) -> list[tuple[str, list[str]]]:
    """Lệnh mở phiên con theo thứ tự thử. auto: codex trước, hết quota/rỗng thì claude."""
    out = []
    if cfg.get("codex_cmd") and pref in ("auto", "codex"):
        # Ảnh tự kiểm (render.mjs still) cần tải font Google → sandbox phải cho mạng (lượt chạy thật 2026-12-08:
        # ERR_NETWORK_ACCESS_DENIED khi thiếu cờ này).
        out.append(("codex", [*cfg["codex_cmd"], "exec", "--skip-git-repo-check", "--sandbox", "workspace-write",
                              "-c", "sandbox_workspace_write.network_access=true", "-C", str(job), "-"]))
    if cfg.get("claude_cmd") and pref in ("auto", "claude"):
        import os
        model = os.environ.get("VREMAKE_BATCH_MODEL", "sonnet")
        # Chỉ cho sửa file và chạy lệnh trong job (lint, tsc, render still); không bỏ qua hỏi quyền toàn cục.
        out.append(("claude", [*cfg["claude_cmd"], "-p", "--output-format", "text", "--model", model,
                               "--permission-mode", "acceptEdits", "--add-dir", str(job),
                               "--allowedTools", "Read,Edit,Write,Glob,Grep,Bash"]))
    return out


if __name__ == "__main__":
    sys.exit(main())
