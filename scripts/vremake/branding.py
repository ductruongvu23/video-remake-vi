"""Yêu cầu nhận diện kênh của một job: logo, intro, outro kêu gọi theo dõi.

Lưu trong JOB/job.json, khoá "branding":

    {"asked": true,                       # đã hỏi người dùng (kể cả khi họ không muốn gì)
     "channel": "Tên kênh" | null,
     "logo":  {"path": "...png", "position": "top-right", "size": 0.12, "opacity": 0.9} | null,
     "intro": {"seconds": 2.5, "title": "..." | null, "sound": true} | null,   # sound: tiếng intro tự sinh
     "outro": {"seconds": 5.0, "text": "Theo dõi kênh ... để xem thêm", "voice": true} | null}

Thời gian trong shotlist.json / timing.json luôn tính từ đầu PHẦN NỘI DUNG; intro đẩy mọi thứ lùi `intro.seconds`.
"""
from __future__ import annotations

from pathlib import Path

POSITIONS = ("top-right", "top-left", "bottom-right", "bottom-left")
INTRO_RANGE = (1.0, 6.0)
OUTRO_RANGE = (2.0, 10.0)
LOGO_SIZE_RANGE = (0.05, 0.3)
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
DEFAULT_OUTRO = "Theo dõi kênh để xem thêm video mới nhé!"


class BrandingError(ValueError):
    pass


def _rng(v: float, lo_hi: tuple[float, float], what: str) -> float:
    lo, hi = lo_hi
    v = float(v)
    if not lo <= v <= hi:
        raise BrandingError(f"{what} phải trong {lo}–{hi}, nhận {v}")
    return round(v, 2)


def build(*, channel: str | None = None, logo: str | None = None, logo_pos: str = "top-right",
          logo_size: float = 0.12, logo_opacity: float = 0.9, intro: float | None = None,
          intro_title: str | None = None, intro_sound: bool = True, outro: float | None = None,
          outro_text: str | None = None, outro_voice: bool = True) -> dict:
    """Tạo khối branding từ tham số dòng lệnh; kiểm tra file logo và khoảng giá trị."""
    b: dict = {"asked": True, "channel": (channel or "").strip() or None, "logo": None, "intro": None, "outro": None}
    if logo:
        p = Path(logo).expanduser().resolve()
        if not p.exists():
            raise BrandingError(f"Không thấy file logo: {p}")
        if p.suffix.lower() not in IMAGE_EXT:
            raise BrandingError(f"Logo phải là ảnh ({', '.join(sorted(IMAGE_EXT))}), nhận {p.suffix}")
        if logo_pos not in POSITIONS:
            raise BrandingError(f"Vị trí logo phải là một trong {', '.join(POSITIONS)}")
        b["logo"] = {"path": str(p), "position": logo_pos,
                     "size": _rng(logo_size, LOGO_SIZE_RANGE, "Cỡ logo (tỉ lệ chiều ngang)"),
                     "opacity": _rng(logo_opacity, (0.2, 1.0), "Độ đậm logo")}
    if intro:
        b["intro"] = {"seconds": _rng(intro, INTRO_RANGE, "Intro (giây)"),
                      "title": (intro_title or "").strip() or None, "sound": bool(intro_sound)}
    if outro:
        b["outro"] = {"seconds": _rng(outro, OUTRO_RANGE, "Outro (giây)"),
                      "text": (outro_text or "").strip() or DEFAULT_OUTRO, "voice": bool(outro_voice)}
    return b


def of_job(jd: dict) -> dict | None:
    """Khối branding của job.json, hoặc None nếu chưa hỏi người dùng."""
    b = jd.get("branding")
    return b if isinstance(b, dict) and b.get("asked") else None


def intro_seconds(b: dict | None) -> float:
    return float(b["intro"]["seconds"]) if b and b.get("intro") else 0.0


def outro_seconds(b: dict | None) -> float:
    return float(b["outro"]["seconds"]) if b and b.get("outro") else 0.0


def summary(b: dict | None) -> str:
    if b is None:
        return "chưa hỏi"
    parts = []
    if b.get("channel"):
        parts.append(f"kênh «{b['channel']}»")
    lg = b.get("logo")
    parts.append(f"logo {Path(lg['path']).name} ({lg['position']}, {int(lg['size'] * 100)}% ngang)" if lg else "không logo")
    it = b.get("intro")
    parts.append((f"intro {it['seconds']} s" + ("" if it.get("sound", True) else " (không tiếng)")) if it else "không intro")
    ot = b.get("outro")
    parts.append(f"outro {ot['seconds']} s «{ot['text']}»{' (có đọc)' if ot['voice'] else ''}" if ot else "không outro")
    return " · ".join(parts)
