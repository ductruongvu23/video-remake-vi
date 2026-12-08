"""Chuẩn hoá chữ cho TTS tiếng Việt: số, ký hiệu toán, phiên bản, tên phím/tên nước ngoài."""
from __future__ import annotations

import re
from pathlib import Path

DIGITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
SCALES = ["", "nghìn", "triệu", "tỷ"]


def load_lexicon(path: Path) -> dict[str, str]:
    lex: dict[str, str] = {}
    if not Path(path).exists():
        return lex
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#") or "\t" not in line:
            continue
        k, v = line.split("\t", 1)
        lex[k.strip()] = v.strip()
    return lex


def _tens_units(n: int, full: bool) -> str:
    """0..99; full=True khi đứng sau hàng trăm (cần 'linh')."""
    t, u = divmod(n, 10)
    if t == 0:
        if u == 0:
            return ""
        return ("linh " if full else "") + DIGITS[u]
    if t == 1:
        w = "mười"
        if u == 5:
            return w + " lăm"
        return w + ("" if u == 0 else " " + DIGITS[u])
    w = DIGITS[t] + " mươi"
    if u == 0:
        return w
    if u == 1:
        return w + " mốt"
    if u == 4:
        return w + " tư"
    if u == 5:
        return w + " lăm"
    return w + " " + DIGITS[u]


def _three(n: int, full: bool) -> str:
    h, r = divmod(n, 100)
    if h == 0 and not full:
        return _tens_units(r, False)
    head = DIGITS[h] + " trăm"
    rest = _tens_units(r, True)
    return head + (" " + rest if rest else "")


def _int_words(n: int) -> str:
    if n == 0:
        return "không"
    groups = []
    while n:
        n, g = divmod(n, 1000)
        groups.append(g)
    parts = []
    for i in range(len(groups) - 1, -1, -1):
        g = groups[i]
        if g == 0:
            continue
        is_lead = i == len(groups) - 1
        words = _three(g, full=not is_lead)
        parts.append(words + (" " + SCALES[i] if SCALES[i] else ""))
    return " ".join(parts)


def number_to_words(token: str) -> str:
    token = token.strip()
    neg = token.startswith("-")
    token = token.lstrip("-")
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", token):
        token = token.replace(".", "")
    if "," in token or "." in token:
        whole, frac = re.split(r"[.,]", token, maxsplit=1)
        w = _int_words(int(whole)) + " phẩy " + " ".join(DIGITS[int(c)] for c in frac) \
            if len(frac) > 2 or frac.startswith("0") else _int_words(int(whole)) + " phẩy " + _int_words(int(frac))
    else:
        w = _int_words(int(token))
    return ("âm " if neg else "") + w


def _apply_lexicon(text: str, lex: dict[str, str]) -> str:
    for k in sorted(lex, key=len, reverse=True):
        text = re.sub(rf"(?<![\w-]){re.escape(k)}(?![\w-])", lex[k], text, flags=re.I)
    return text


OPS = [("≥", " lớn hơn hoặc bằng "), ("≤", " nhỏ hơn hoặc bằng "), ("≠", " khác "), ("×", " nhân "),
       ("÷", " chia "), ("π", "pi"), ("∞", "vô cùng"), ("°", " độ")]


def normalize(text: str, lexicon: dict[str, str]) -> str:
    t = _apply_lexicon(text, lexicon)
    t = re.sub(r"\bv(\d+)\.(\d+)\b", lambda m: f"phiên bản {number_to_words(m.group(1))} chấm "
               f"{number_to_words(m.group(2))}", t)
    t = re.sub(r"(\d+(?:[.,]\d+)?)\s*%", lambda m: number_to_words(m.group(1)) + " phần trăm", t)
    t = re.sub(r"√\s*\(?", "căn ", t)
    t = re.sub(r"\^\s*(\d+)", lambda m: " mũ " + number_to_words(m.group(1)), t)
    t = re.sub(r"(?<![\w.,])(\d+)\s*/\s*(\d+)(?![\w.,])",
               lambda m: f"{number_to_words(m.group(1))} phần {number_to_words(m.group(2))}", t)
    for a, b in OPS:
        t = t.replace(a, b)
    # dấu trừ / cộng / bằng giữa các hạng tử
    t = re.sub(r"(?<=[\w)])\s*=\s*", " bằng ", t)
    t = re.sub(r"(?<=[\w)])\s+\+\s+", " cộng ", t)
    t = re.sub(r"(?<=[\w)])\s+-\s+", " trừ ", t)
    # số âm: "-5" đứng sau khoảng trắng/dấu phẩy/đầu câu
    t = re.sub(r"(?:(?<=^)|(?<=[\s,(]))-(\d+(?:[.,]\d+)?)", lambda m: number_to_words("-" + m.group(1)), t)

    t = re.sub(r"(\d)([A-Za-z])", r"\1 \2", t)  # "5x" → "5 x"

    def num(m: re.Match) -> str:
        return number_to_words(m.group(0))
    t = re.sub(r"\d+(?:[.,]\d+)*", num, t)
    # "5x" → "năm x" đã có khoảng trắng? chèn khoảng giữa chữ số đã đổi và chữ cái dính liền
    t = re.sub(r"(?<=[a-zà-ỹ])(?=[A-Za-z])", "", t)
    t = re.sub(r"\s+([.,;:!?])", r"\1", t)
    return re.sub(r"\s{2,}", " ", t).strip()
