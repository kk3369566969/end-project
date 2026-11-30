# -*- coding: utf-8 -*-
"""
make_images.py - 把真实源码与控制台日志渲染为截图（代码编辑器 / 终端 风格）
用于实验报告中"关键代码片段截图"与"运行情况截图"。
"""
import os
import re
import unicodedata

from PIL import Image, ImageDraw, ImageFont

FONT_DIR = "C:/Windows/Fonts"
MONO = os.path.join(FONT_DIR, "consola.ttf")       # Consolas
MONO_B = os.path.join(FONT_DIR, "consolab.ttf")
CJK = os.path.join(FONT_DIR, "msyh.ttc")           # 微软雅黑

THEME = {
    "bg": "#1E1E1E", "bar": "#323233", "gutter": "#2A2A2A",
    "ln": "#858585", "fg": "#D4D4D4", "sel": "#264F78",
    "kw": "#569CD6", "str": "#CE9178", "com": "#6A9955",
    "num": "#B5CEA8", "fn": "#DCDCAA", "cls": "#4EC9B0",
    "green": "#4EC9B0", "red": "#F48771", "yellow": "#DCDCAA",
    "cyan": "#4FC1FF", "gray": "#9A9A9A", "white": "#E8E8E8",
}

KEYWORDS = {
    "def", "class", "import", "from", "return", "if", "elif", "else", "for",
    "while", "in", "not", "and", "or", "with", "as", "try", "except",
    "finally", "raise", "lambda", "None", "True", "False", "self", "pass",
    "break", "continue", "global", "yield", "assert", "del", "is",
}


def is_cjk(ch):
    return unicodedata.east_asian_width(ch) in ("W", "F")


def load(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


class Ctx:
    def __init__(self, size=15):
        self.fa = load(MONO, size)
        self.fab = load(MONO_B, size)
        self.fc = load(CJK, size)
        self.size = size
        self.cw = self.fa.getlength("M")

    def font(self, ch, bold=False):
        return self.fc if is_cjk(ch) else (self.fab if bold else self.fa)

    def width(self, s, bold=False):
        return sum(self.font(c, bold).getlength(c) for c in s)


def tokenize(line):
    """极简 Python 语法着色。返回 [(text, color)]。"""
    out = []
    i, n = 0, len(line)
    while i < n:
        ch = line[i]
        # 注释
        if ch == "#":
            out.append((line[i:], THEME["com"]))
            break
        # 字符串
        if ch in "\"'":
            q = line[i:i + 3] if line[i:i + 3] in ('"""', "'''") else ch
            j = line.find(q, i + len(q))
            j = n if j < 0 else j + len(q)
            out.append((line[i:j], THEME["str"]))
            i = j
            continue
        # 数字
        if ch.isdigit():
            m = re.match(r"[\d.]+", line[i:])
            out.append((m.group(), THEME["num"]))
            i += len(m.group())
            continue
        # 标识符
        if ch.isascii() and (ch.isalpha() or ch == "_"):
            m = re.match(r"[A-Za-z_]\w*", line[i:])
            w = m.group()
            if w in KEYWORDS:
                c = THEME["kw"]
            elif line[i + len(w):i + len(w) + 1] == "(":
                c = THEME["fn"]
            elif w[0].isupper():
                c = THEME["cls"]
            else:
                c = THEME["fg"]
            out.append((w, c))
            i += len(w)
            continue
        out.append((ch, THEME["fg"]))
        i += 1
    return out


def render_code(src, start, end, out_path, title="spider.py", width=1480):
    """渲染代码片段（带行号与语法高亮）。"""
    ctx = Ctx(14)
    lines = src.splitlines()[start - 1:end]
    gutter = 58
    pad, lh = 14, 24
    head = 34
    h = head + pad * 2 + lh * len(lines)
    img = Image.new("RGB", (width, h), THEME["bg"])
    d = ImageDraw.Draw(img)

    # 标题栏
    d.rectangle([0, 0, width, head], fill=THEME["bar"])
    for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
        d.ellipse([14 + i * 20, 11, 26 + i * 20, 23], fill=c)
    d.text((86, 9), title, font=ctx.fc, fill="#C8C8C8")

    # 行号槽
    d.rectangle([0, head, gutter, h], fill=THEME["gutter"])
    y = head + pad
    for k, line in enumerate(lines):
        no = start + k
        num = str(no)
        d.text((gutter - 12 - ctx.width(num), y + 1), num,
               font=ctx.fa, fill=THEME["ln"])
        x = gutter + 12
        for text, color in tokenize(line):
            bold = "def " in line or "class " in line
            for ch in text:
                f = ctx.font(ch, bold and ch.isalpha())
                d.text((x, y), ch, font=f, fill=color)
                x += f.getlength(ch)
        y += lh
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)
    return out_path


def colorize(line):
    """终端日志着色规则。"""
    s = line
    if s.startswith("$"):
        return [(s, THEME["yellow"])]
    if s.startswith("===") or s.startswith("-" * 10):
        return [(s, THEME["gray"])]
    m = re.match(r"(\[\d{2}:\d{2}:\d{2}\]\s)(.*)", s)
    pre, rest = (m.group(1), m.group(2)) if m else ("", s)
    parts = [(pre, THEME["gray"])] if pre else []
    if re.match(r"#\d+\s", rest):
        mm = re.match(r"(#\d+\s+\w+\s+)(OK |ERR)(\s*\d*\s*[\d,]*B\s*[\d.]+ms\s*)(.*)", rest)
        if mm:
            parts.append((mm.group(1), THEME["cyan"]))
            parts.append((mm.group(2),
                          THEME["green"] if mm.group(2).strip() == "OK" else THEME["red"]))
            parts.append((mm.group(3), THEME["gray"]))
            parts.append((mm.group(4), THEME["white"]))
            return parts
    if rest.startswith("完成") or rest.startswith("总耗时") or rest.startswith("平均") \
            or rest.startswith("明细") or rest.startswith("全部") or rest.startswith("解析") \
            or rest.startswith("去重"):
        return parts + [(rest, THEME["cyan"])]
    if rest.startswith("IMG#"):
        parts.append((rest, THEME["white"]))
        return parts
    return parts + [(rest, THEME["fg"])]


def render_terminal(log_path, out_path, width=1480, max_lines=44, title=None,
                    tail=True):
    """渲染控制台输出截图。"""
    ctx = Ctx(14)
    with open(log_path, encoding="utf-8") as f:
        raw = [l.rstrip("\n") for l in f]
    lines = raw[-max_lines:] if tail else raw[:max_lines]
    head, pad, lh = 34, 14, 23
    h = head + pad * 2 + lh * len(lines)
    img = Image.new("RGB", (width, h), "#0C0C0C")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, head], fill=THEME["bar"])
    for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
        d.ellipse([14 + i * 20, 11, 26 + i * 20, 23], fill=c)
    d.text((86, 9), title or os.path.basename(log_path), font=ctx.fc, fill="#C8C8C8")
    y = head + pad
    for line in lines:
        x = 16
        for text, color in colorize(line):
            d.text((x, y), text, font=ctx.fc, fill=color)
            x += ctx.fc.getlength(text)
        y += lh
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)
    return out_path


if __name__ == "__main__":
    base = os.path.dirname(os.path.abspath(__file__))
    src = open(os.path.join(base, "spider.py"), encoding="utf-8").read()
    shot = os.path.join(base, "output", "shots")
    render_code(src, 100, 140, os.path.join(shot, "code_1.png"))
    print("ok", shot)
