# -*- coding: utf-8 -*-
"""第 10 章配图：手写 SVG → Chrome headless 截图 → PNG（本机无 matplotlib）。"""
import math
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path("D:/work/end-project/information-work/new_bigwork2")
FIG = ROOT / "docs" / "figs"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

NAVY = "#1f3a5f"
TEAL = "#2e7d8f"
AMBER = "#c08428"
GREY = "#5b6770"
ACCENT = "#8c3b3b"
INK = "#1a1a1a"
GRID = "#ccd6de"

FONT = "'Microsoft YaHei','SimHei',sans-serif"


def px(v):
    return f"{v:.1f}"


# ------------------------------------------------------------------ 图 15 雷达
def radar_svg():
    W, H = 660, 520
    cx, cy, R = 330, 228, 176
    dims = ["全网覆盖", "查询表达力", "中文切分", "结果呈现", "可解释与可控", "隐私克制"]
    series = [
        ("Google", [5.0, 5.0, 4.0, 5.0, 3.0, 2.5], ACCENT, 1.0),
        ("百度", [5.0, 4.0, 5.0, 4.5, 2.5, 2.0], AMBER, 0.95),
        ("DuckDuckGo", [3.5, 4.0, 3.0, 3.5, 3.5, 5.0], TEAL, 0.7),
        ("本系统", [1.0, 3.5, 2.5, 2.0, 5.0, 5.0], NAVY, 1.0),
    ]

    n = len(dims)
    angs = [-math.pi / 2 + i * 2 * math.pi / n for i in range(n)]

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
           f'viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="#ffffff"/>']

    # 同心网格
    for k in range(1, 6):
        r = R * k / 5
        pts = " ".join(f"{px(cx + r * math.cos(a))},{px(cy + r * math.sin(a))}" for a in angs)
        out.append(f'<polygon points="{pts}" fill="none" stroke="{GRID}" stroke-width="1"/>')
    # 轴线
    for a in angs:
        out.append(f'<line x1="{cx}" y1="{cy}" x2="{px(cx + R * math.cos(a))}" '
                   f'y2="{px(cy + R * math.sin(a))}" stroke="{GRID}" stroke-width="1"/>')


    # 数据多边形
    for name, vals, color, opacity in series:
        pts = []
        for a, v in zip(angs, vals):
            r = R * v / 5
            pts.append(f"{px(cx + r * math.cos(a))},{px(cy + r * math.sin(a))}")
        p = " ".join(pts)
        out.append(f'<polygon points="{p}" fill="{color}" fill-opacity="0.08" '
                   f'stroke="{color}" stroke-width="2" stroke-linejoin="round"/>')
        for pt in pts:
            x, y = pt.split(",")
            out.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{color}"/>')

    # 轴标签
    for a, d in zip(angs, dims):
        lx = cx + (R + 34) * math.cos(a)
        ly = cy + (R + 34) * math.sin(a)
        anchor = "middle"
        if abs(math.cos(a)) > 0.3:
            anchor = "start" if math.cos(a) > 0 else "end"
        dy = 5
        if math.sin(a) < -0.5:
            dy = -2
        if math.sin(a) > 0.5:
            dy = 16
        out.append(f'<text x="{px(lx)}" y="{px(ly + dy)}" font-family="{FONT}" font-size="16" '
                   f'fill="{INK}" text-anchor="{anchor}">{d}</text>')

    # 图例
    lx = 30
    for i, (name, _, color, _) in enumerate(series):
        x0 = lx + i * 148
        out.append(f'<line x1="{x0}" y1="488" x2="{x0 + 26}" y2="488" stroke="{color}" '
                   f'stroke-width="3"/>')
        out.append(f'<circle cx="{x0 + 13}" cy="488" r="3.4" fill="{color}"/>')
        out.append(f'<text x="{x0 + 34}" y="494" font-family="{FONT}" font-size="15" '
                   f'fill="{INK}">{name}</text>')

    out.append("</svg>")
    return "\n".join(out), W, H


# ------------------------------------------------------------------ 图 16 散点
def oss_svg():
    W, H = 780, 452
    L, Rr, T, B = 96, 744, 50, 356
    x0, x1 = 0.0, 5.2
    y0, y1 = 0.8, 5.3

    def X(v):
        return L + (v - x0) / (x1 - x0) * (Rr - L)

    def Y(v):
        return B - (v - y0) / (y1 - y0) * (B - T)

    items = [
        ("SQLite FTS5", 0.7, 1.9, 620, (10, 26), "start"),
        ("本系统", 1.9, 2.55, 620, (-10, -18), "middle"),
        ("Meilisearch", 1.45, 3.35, 560, (18, -8), "start"),
        ("Lucene", 2.62, 3.55, 1100, (8, -26), "start"),
        ("Solr", 3.60, 4.18, 760, (-14, 6), "end"),
        ("Elasticsearch", 4.22, 4.72, 1250, (16, 6), "start"),
    ]
    colors = {"SQLite FTS5": GREY, "本系统": NAVY, "Meilisearch": TEAL,
              "Lucene": NAVY, "Solr": AMBER, "Elasticsearch": ACCENT}

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
           f'viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="#ffffff"/>']

    # 背景分区
    out.append(f'<rect x="{L}" y="{T}" width="{px(X(2.2) - L)}" height="{px(B - T)}" fill="#f2f5f8"/>')
    out.append(f'<rect x="{px(X(2.2))}" y="{T}" width="{px(X(3.2) - X(2.2))}" height="{px(B - T)}" fill="#fbf7f0"/>')
    out.append(f'<rect x="{px(X(3.2))}" y="{T}" width="{px(Rr - X(3.2))}" height="{px(B - T)}" fill="#f7f1f1"/>')

    for i, (label, xc) in enumerate([("嵌入式 / 单机", 1.05), ("单机服务", 2.7), ("分布式集群", 4.2)]):
        out.append(f'<text x="{px(X(xc))}" y="{T + 22}" font-family="{FONT}" font-size="14" '
                   f'fill="{GREY}" text-anchor="middle">{label}</text>')

    # 网格与刻度
    for v in (1, 2, 3, 4, 5):
        out.append(f'<line x1="{L}" y1="{px(Y(v))}" x2="{Rr}" y2="{px(Y(v))}" stroke="{GRID}" stroke-width="0.8" stroke-dasharray="4 4"/>')
        out.append(f'<text x="{L - 14}" y="{px(Y(v) + 5)}" font-family="{FONT}" font-size="13" fill="{GREY}" text-anchor="end">{v}</text>')
    for v in (0, 1, 2, 3, 4, 5):
        out.append(f'<line x1="{px(X(v))}" y1="{B}" x2="{px(X(v))}" y2="{B + 5}" stroke="{GREY}" stroke-width="1"/>')
        out.append(f'<text x="{px(X(v))}" y="{B + 22}" font-family="{FONT}" font-size="13" fill="{GREY}" text-anchor="middle">{v}</text>')

    # 坐标轴
    out.append(f'<line x1="{L}" y1="{B}" x2="{Rr}" y2="{B}" stroke="{GREY}" stroke-width="1.2"/>')
    out.append(f'<line x1="{L}" y1="{T - 6}" x2="{L}" y2="{B}" stroke="{GREY}" stroke-width="1.2"/>')

    out.append(f'<text x="{px((L + Rr) / 2)}" y="{B + 52}" font-family="{FONT}" font-size="15" '
               f'fill="{INK}" text-anchor="middle">部署与运维成本 →</text>')
    out.append(f'<text x="26" y="{px((T + B) / 2)}" font-family="{FONT}" font-size="15" '
               f'fill="{INK}" text-anchor="middle" transform="rotate(-90 26 {px((T + B) / 2)})">检索功能完备度 →</text>')

    # 气泡
    for name, x, y, size, (dx, dy), anchor in items:
        c = colors[name]
        r = math.sqrt(size) / 5.4
        xc, yc = X(x), Y(y)
        out.append(f'<circle cx="{px(xc)}" cy="{px(yc)}" r="{px(r)}" fill="{c}" fill-opacity="0.22" '
                   f'stroke="{c}" stroke-width="1.4"/>')
        out.append(f'<circle cx="{px(xc)}" cy="{px(yc)}" r="3.2" fill="{c}"/>')
        weight = ' font-weight="bold"' if name == "本系统" else ""
        out.append(f'<text x="{px(xc + dx)}" y="{px(yc + dy)}" font-family="{FONT}" font-size="15" '
                   f'fill="{INK}" text-anchor="{anchor}"{weight}>{name}</text>')

    out.append(f'<text x="{Rr - 4}" y="{B + 88}" font-family="{FONT}" font-size="12.5" '
               f'fill="{GREY}" text-anchor="end">气泡大小 ≈ 生态与文档成熟度</text>')
    out.append("</svg>")
    return "\n".join(out), W, H


def shoot(svg, name, w, h):
    html = FIG / f"_{name}.html"
    html.write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<style>html,body{margin:0;padding:0;background:#fff;overflow:hidden}"
        "svg{display:block}</style></head><body>\n" + svg + "\n</body></html>",
        encoding="utf-8",
    )
    png = FIG / f"{name}.png"
    tmp = tempfile.mkdtemp(prefix="shot-")
    cmd = [
        CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
        "--hide-scrollbars", "--force-device-scale-factor=2",
        f"--user-data-dir={tmp}",
        f"--window-size={w},{h}",
        f"--screenshot={png}",
        html.as_uri(),
    ]
    subprocess.run(cmd, check=True, capture_output=True, timeout=120)
    html.unlink(missing_ok=True)
    print(name, png.stat().st_size // 1024, "KB", png.exists())
    return png


def pad(name, ratio, bg=(255, 255, 255)):
    from PIL import Image
    path = FIG / f"{name}.png"
    im = Image.open(path).convert("RGB")
    w, h = im.size
    if w / h >= ratio:
        print(f"{name}: {w}x{h} ratio={w/h:.2f} (no pad)")
        return
    tw = int(h * ratio)
    canvas = Image.new("RGB", (tw, h), bg)
    canvas.paste(im, ((tw - w) // 2, 0))
    canvas.save(path)
    print(f"{name}: padded {w}x{h} -> {tw}x{h} ratio={tw/h:.2f}")


if __name__ == "__main__":
    svg, w, h = radar_svg()
    shoot(svg, "fig-engines", w, h)
    svg, w, h = oss_svg()
    shoot(svg, "fig-oss", w, h)
    print("no pad")
