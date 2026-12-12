# -*- coding: utf-8 -*-
"""生成实验报告插图：架构图、流程图、实验曲线。全部使用真实实验数据。"""
import csv
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.facecolor"] = "white"
plt.rcParams["savefig.facecolor"] = "white"

NAVY = "#1f3a5f"
TEAL = "#2e7d8f"
AMBER = "#c08428"
GREY = "#5b6770"
LIGHT = "#eef2f6"
ACCENT = "#8c3b3b"

ROOT = pathlib.Path("D:/work/end-project/information-work/new_bigwork2")
OUT = ROOT / "docs" / "figs"
OUT.mkdir(parents=True, exist_ok=True)


def box(ax, x, y, w, h, text, fc="white", ec=NAVY, fs=11, bold=False, tc="#1a1a1a", lw=1.4, radius=0.02):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.004,rounding_size={radius}",
                       linewidth=lw, edgecolor=ec, facecolor=fc, zorder=3)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color=tc, fontweight="bold" if bold else "normal", zorder=4, linespacing=1.5)


def arrow(ax, p1, p2, color=NAVY, lw=1.4, style="-|>", ls="-", rad=0.0):
    a = FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=13,
                        linewidth=lw, color=color, linestyle=ls, zorder=2,
                        connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2)
    ax.add_patch(a)


# ---------------------------------------------------------------- 图 1 总体架构
def fig_architecture():
    fig, ax = plt.subplots(figsize=(8.4, 5.9))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.6)
    ax.axis("off")

    stages = [
        ("① 网页搜集", "Crawler\nBFS · 去重", 0.25),
        ("② 网页预处理", "HtmlProcessor\n去噪 · 正文", 2.23),
        ("③ 索引构建", "IndexBuilder\nBM25 · 双通道", 4.21),
        ("④ 查询处理", "SearchService\n5 种模式", 6.19),
        ("⑤ 用户界面", "WebServer\n快照 · 统计", 8.17),
    ]
    for title, sub, x in stages:
        box(ax, x, 3.62, 1.80, 1.26, "", fc="white", ec=NAVY)
        ax.text(x + 0.90, 4.58, title, ha="center", va="center", fontsize=10.8,
                color=NAVY, fontweight="bold")
        ax.text(x + 0.90, 4.00, sub, ha="center", va="center", fontsize=8.8, color=GREY,
                linespacing=1.7)

    for i in range(4):
        x0 = stages[i][2] + 1.80
        arrow(ax, (x0 + 0.01, 4.25), (x0 + 0.19, 4.25), color=TEAL, lw=1.6)

    # 输入 / 输出
    box(ax, 0.35, 5.32, 3.0, 0.62, "种子 URL", fc=LIGHT, ec=GREY, fs=10.5)
    arrow(ax, (1.35, 5.3), (1.21, 4.92), color=GREY)
    box(ax, 6.55, 5.32, 3.44, 0.62, "浏览器展示 · JSON 接口", fc=LIGHT, ec=GREY, fs=10.5)
    arrow(ax, (8.6, 4.9), (8.6, 5.3), color=GREY)

    # 存储层
    stores = [
        ("data/pages\n原始网页", 1.78),
        ("data/meta.jsonl\n抓取元数据", 3.6),
        ("data/index\n倒排索引", 5.42),
        ("data/out\n实验数据", 7.9),
    ]
    ax.text(0.35, 2.72, "落盘", ha="left", va="center", fontsize=9.5, color=GREY, style="italic")
    for text, x in stores:
        box(ax, x, 2.05, 1.55, 0.86, text, fc="#f7f4ec", ec=AMBER, fs=9.4, tc="#5c4418", radius=0.015)
    arrow(ax, (1.21, 3.6), (2.15, 2.93), color=AMBER, ls=(0, (4, 2)), lw=1.0)
    arrow(ax, (3.19, 3.6), (3.19, 2.93), color=AMBER, ls=(0, (4, 2)), lw=1.0)
    arrow(ax, (5.17, 3.6), (5.17, 2.93), color=AMBER, ls=(0, (4, 2)), lw=1.0)
    arrow(ax, (7.15, 3.6), (7.6, 2.93), color=AMBER, ls=(0, (4, 2)), lw=1.0)

    ax.text(5.0, 1.55, "公共支撑：Env（路径与参数）· Log · Json · Util · BM25Similarity(k1=1.2, b=0.75)",
            ha="center", va="center", fontsize=9.6, color=GREY)
    ax.plot([0.5, 9.5], [1.02, 1.02], color="#d5dbe2", lw=1)
    ax.text(5.0, 0.72, "全部实现基于 JDK 17 + Apache Lucene 9.11 + jsoup，无外部检索服务依赖",
            ha="center", va="center", fontsize=9.6, color=GREY)

    plt.tight_layout()
    fig.savefig(OUT / "fig-architecture.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 图 2 工作流程
def fig_flow():
    fig, ax = plt.subplots(figsize=(7.2, 8.0))
    ax.set_xlim(0, 8.4)
    ax.set_ylim(0.4, 9.0)
    ax.axis("off")

    cx, w = 2.55, 2.5
    steps = [
        (8.3, "种子 URL 入队"),
        (7.45, "取队首 URL"),
        (6.6, "URL 规范化 + 已访问判定"),
        (5.75, "robots.txt 允许？"),
    ]
    for y, t in steps:
        if t.endswith("？"):
            ax.add_patch(Polygon([[cx + w / 2, y + 0.34], [cx + w / 2 + 0.95, y],
                                  [cx + w / 2, y - 0.34], [cx + w / 2 - 0.95, y]],
                                 closed=True, facecolor="#fdf6e8", edgecolor=AMBER, lw=1.4, zorder=3))
            ax.text(cx + w / 2, y, t, ha="center", va="center", fontsize=10.6, color="#5c4418", zorder=4)
        else:
            box(ax, cx, y - 0.28, w, 0.56, t, fs=11)

    for i in range(3):
        arrow(ax, (cx + w / 2, steps[i][0] - 0.3), (cx + w / 2, steps[i + 1][0] + 0.3))

    # 拒绝分支
    arrow(ax, (cx + w / 2 + 0.95, 5.75), (6.55, 5.75), color=ACCENT, lw=1.2)
    ax.text(6.62, 5.75, "否\n跳过", ha="left", va="center", fontsize=8.8, color=ACCENT, linespacing=1.4)

    lower = [
        (4.78, "HTTP GET（超时 · UA · 4MB）"),
        (3.95, "字符集判定 → 解析 DOM"),
        (3.12, "正文 SHA-1 重复？"),
    ]
    arrow(ax, (cx + w / 2, 5.41), (cx + w / 2, 5.06))
    box(ax, cx, 4.78 - 0.28, w, 0.56, lower[0][1], fs=10.6)
    arrow(ax, (cx + w / 2, 4.5), (cx + w / 2, 4.23))
    box(ax, cx, 3.95 - 0.28, w, 0.56, lower[1][1], fs=10.6)
    arrow(ax, (cx + w / 2, 3.67), (cx + w / 2, 3.46))
    ax.add_patch(Polygon([[cx + w / 2, 3.12 + 0.34], [cx + w / 2 + 0.95, 3.12],
                          [cx + w / 2, 3.12 - 0.34], [cx + w / 2 - 0.95, 3.12]],
                         closed=True, facecolor="#fdf6e8", edgecolor=AMBER, lw=1.4, zorder=3))
    ax.text(cx + w / 2, 3.12, "正文 SHA-1 重复？", ha="center", va="center", fontsize=10.4,
            color="#5c4418", zorder=4)

    box(ax, 5.2, 2.78, 1.72, 0.68, "丢弃（保留首份）", fc="#f7eaea", ec=ACCENT, fs=8.6, tc="#6b2b2b")
    arrow(ax, (cx + w - 0.02, 3.12), (5.18, 3.12), color=ACCENT, lw=1.2)
    ax.text(4.92, 3.32, "是", fontsize=8.6, color=ACCENT)

    arrow(ax, (cx + w / 2, 2.78), (cx + w / 2, 2.44))
    ax.text(cx + w / 2 + 0.1, 2.6, "否", fontsize=8.6, color=GREY)
    box(ax, cx, 1.88, w, 0.56, "写 HTML + 元数据 · 链接入队", fs=10.4)
    arrow(ax, (cx + w / 2, 1.86), (cx + w / 2, 1.46))
    box(ax, cx, 0.9, w, 0.56, "队列非空？继续 / 结束", fs=10.4, fc=LIGHT, ec=GREY)

    # 回边
    arrow(ax, (cx + 0.02, 1.18), (0.9, 1.18), color=TEAL, ls=(0, (5, 3)), lw=1.1, style="-")
    ax.plot([0.9, 0.9], [1.18, 7.45], color=TEAL, ls=(0, (5, 3)), lw=1.1)
    arrow(ax, (0.9, 7.45), (cx - 0.02, 7.45), color=TEAL, ls=(0, (5, 3)), lw=1.1)
    ax.text(0.78, 4.3, "BFS 循环（深度 ≤ 2）", rotation=90, ha="center", va="center",
            fontsize=8.6, color=TEAL)

    # 右侧索引支线
    box(ax, 5.2, 0.66, 2.9, 1.52,
        "索引阶段（离线）\n① 去噪声节点\n② 选正文容器\n③ 分块抽段落\n④ 双字段切词建索引",
        fc="#eef6f7", ec=TEAL, fs=9.8, tc="#1c4a54")
    arrow(ax, (cx + w + 0.02, 2.12), (5.18, 1.62), color=TEAL, style="-|>")
    ax.text(5.24, 2.32, "data/pages", fontsize=8.4, color=TEAL, ha="left")

    plt.tight_layout()
    fig.savefig(OUT / "fig-flow.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 图 3 索引效率
def fig_bench():
    rows = list(csv.DictReader((ROOT / "data/out/bench-index.csv").open(encoding="utf-8-sig")))
    docs = [int(r["文档数"]) for r in rows]
    total = [float(r["总耗时ms"]) for r in rows]
    per = [float(r["单篇耗时ms"]) for r in rows]
    size = [float(r["索引体积KB"]) for r in rows]
    per_kb = [float(r["单篇索引KB"]) for r in rows]

    fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.9))

    ax = axes[0]
    bars = ax.bar([str(d) for d in docs], total, width=0.52, color=NAVY, alpha=0.85,
                  label="总耗时", zorder=3)
    for b, v in zip(bars, total):
        ax.text(b.get_x() + b.get_width() / 2, v + 7, f"{v:.0f}", ha="center", fontsize=8.6, color=NAVY)
    ax.set_ylim(0, max(total) * 1.28)
    ax.set_ylabel("建索引总耗时 / ms", fontsize=9.5)
    ax.set_xlabel("文档数", fontsize=9.5)
    ax2 = ax.twinx()
    ax2.plot([str(d) for d in docs], per, marker="o", color=AMBER, lw=1.8, ms=5,
             label="单篇耗时", zorder=4)
    for i, (x, v) in enumerate(zip([str(d) for d in docs], per)):
        if v >= 20:
            right = i < len(per) - 1
            ax2.annotate(f"{v:.1f}", (x, v), textcoords="offset points",
                         xytext=(16 if right else -16, 0), ha="left" if right else "right",
                         va="center", fontsize=8.2, color=AMBER)
        else:
            ax2.annotate(f"{v:.1f}", (x, v), textcoords="offset points", xytext=(0, 11),
                         ha="center", va="bottom", fontsize=8.2, color=AMBER)
    ax2.set_ylim(0, max(per) * 1.45)
    ax2.set_ylabel("单篇耗时 / ms", fontsize=9.5, color=AMBER)
    ax2.tick_params(axis="y", colors=AMBER)
    ax.set_title("(a) 建索引耗时随语料规模的变化", fontsize=10.5, color=NAVY, pad=8)
    ax.grid(axis="y", ls=":", color="#c9d2da", zorder=0)
    ax.set_axisbelow(True)

    ax = axes[1]
    bars = ax.bar([str(d) for d in docs], size, width=0.52, color=TEAL, alpha=0.9, zorder=3)
    for b, v in zip(bars, size):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.4, f"{v:.1f}", ha="center", fontsize=8.6, color="#1c4a54")
    ax.set_ylim(0, max(size) * 1.34)
    ax.set_ylabel("索引体积 / KB", fontsize=9.5)
    ax.set_xlabel("文档数", fontsize=9.5)
    for b, v, k in zip(bars, size, per_kb):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.6, f"{v:.1f}", ha="center",
                fontsize=8.6, color="#1c4a54")
        ax.text(b.get_x() + b.get_width() / 2, v + 7.2, f"{k:.2f} KB/篇", ha="center",
                fontsize=7.8, color=AMBER)
    ax.set_title("(b) 索引体积近似线性增长", fontsize=10.5, color=NAVY, pad=8)
    ax.grid(axis="y", ls=":", color="#c9d2da", zorder=0)
    ax.set_axisbelow(True)

    for a in axes:
        for s in ("top",):
            a.spines[s].set_visible(False)
    plt.tight_layout()
    fig.savefig(OUT / "fig-bench.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 图 4 噪声与正文
def fig_noise():
    rows = list(csv.DictReader((ROOT / "data/out/perdoc.csv").open(encoding="utf-8-sig")))
    noise = [float(r["noise"]) * 100 for r in rows]
    chars = [int(r["textChars"]) for r in rows]
    depth = [int(r["depth"]) for r in rows]

    fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.7))

    ax = axes[0]
    ax.hist(noise, bins=[20, 25, 30, 35, 40, 45, 50, 55], color=NAVY, alpha=0.82,
            edgecolor="white", zorder=3)
    ax.axvline(sum(noise) / len(noise), color=ACCENT, ls="--", lw=1.4, zorder=4)
    ax.set_ylim(0, 9.6)
    ax.text(sum(noise) / len(noise) + 0.6, 8.6,
            f"均值 {sum(noise)/len(noise):.1f}%", color=ACCENT, fontsize=8.8)
    ax.set_xlabel("单页噪声占比 / %", fontsize=9.5)
    ax.set_ylabel("页面数", fontsize=9.5)
    ax.set_title("(a) 模板噪声占比分布", fontsize=10.5, color=NAVY, pad=8)
    ax.grid(axis="y", ls=":", color="#c9d2da", zorder=0)
    ax.set_axisbelow(True)

    ax = axes[1]
    colors = {0: TEAL, 1: NAVY, 2: AMBER}
    for d in sorted(set(depth)):
        xs = [c for c, dd in zip(chars, depth) if dd == d]
        ys = [n for n, dd in zip(noise, depth) if dd == d]
        ax.scatter(xs, ys, s=46, color=colors.get(d, GREY), alpha=0.85,
                   edgecolor="white", linewidth=0.8, label=f"抓取深度 {d}", zorder=3)
    ax.set_xlabel("正文长度 / 字", fontsize=9.5)
    ax.set_ylabel("噪声占比 / %", fontsize=9.5)
    ax.set_title("(b) 正文长度与噪声占比的关系", fontsize=10.5, color=NAVY, pad=8)
    ax.annotate("站点首页：正文最长、\n噪声占比最低", xy=(798, 22.1), xytext=(470, 22.6),
                fontsize=8.0, color=GREY,
                arrowprops=dict(arrowstyle="->", color=GREY, lw=0.9))
    ax.annotate("短页面：模板占比高", xy=(163, 60.3), xytext=(300, 56.5),
                fontsize=8.0, color=GREY,
                arrowprops=dict(arrowstyle="->", color=GREY, lw=0.9))
    ax.legend(fontsize=8.2, frameon=False, loc="center right")
    ax.grid(ls=":", color="#c9d2da", zorder=0)
    ax.set_axisbelow(True)

    for a in axes:
        a.spines["top"].set_visible(False)
        a.spines["right"].set_visible(False)
    plt.tight_layout()
    fig.savefig(OUT / "fig-noise.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 图 5 模式对比
def fig_modes():
    import glob
    path = sorted(glob.glob(str(ROOT / "data/out/eval-*.csv")))[-1]
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    queries, modes = [], ["智能", "短语", "布尔", "子串/通配", "模糊"]
    table = {}
    for r in rows:
        q = r["查询"]
        if q not in queries:
            queries.append(q)
            table[q] = {}
        table[q][r["模式"]] = int(r["命中数"])

    short = {"智能": "智能", "短语": "短语", "布尔": "布尔", "子串/通配": "子串", "模糊": "模糊"}
    colors = [NAVY, TEAL, "#6b8e6b", AMBER, ACCENT]

    fig, ax = plt.subplots(figsize=(10.0, 3.9))
    n = len(modes)
    width = 0.15
    xs = range(len(queries))
    for i, m in enumerate(modes):
        vals = [table[q].get(m, 0) for q in queries]
        pos = [x + (i - (n - 1) / 2) * width for x in xs]
        bars = ax.bar(pos, vals, width=width * 0.92, color=colors[i], label=short[m], zorder=3)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.18, str(v), ha="center",
                    fontsize=7.4, color=colors[i])

    ax.set_xticks(list(xs))
    ax.set_xticklabels(queries, fontsize=9.2)
    ax.set_ylabel("命中文档数", fontsize=9.5)
    ax.set_ylim(0, max(max(t.values()) for t in table.values()) * 1.32)
    ax.legend(ncol=5, fontsize=8.6, frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, 1.14))
    ax.grid(axis="y", ls=":", color="#c9d2da", zorder=0)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    fig.savefig(OUT / "fig-modes.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 图 6 倒排索引原理
def fig_inverted():
    fig, ax = plt.subplots(figsize=(10.6, 4.7))
    ax.set_xlim(0, 11.2)
    ax.set_ylim(0, 5.3)
    ax.axis("off")

    docs = [
        ("D1", "倒排索引 / 是 / 搜索引擎 / 的 / 核心"),
        ("D2", "中文分词 / 影响 / 检索 / 质量"),
        ("D3", "倒排索引 / 与 / 中文分词"),
    ]
    for i, (name, text) in enumerate(docs):
        y = 4.35 - i * 1.18
        box(ax, 0.15, y - 0.44, 3.62, 0.88, "", fc="white", ec="#8f9ba6", lw=1.1)
        ax.text(0.36, y + 0.20, name, ha="left", va="center", fontsize=9.6,
                color=NAVY, fontweight="bold")
        ax.text(1.12, y + 0.20, "分词结果", ha="left", va="center", fontsize=8.2, color=GREY)
        ax.text(0.36, y - 0.14, text, ha="left", va="center", fontsize=8.8, color="#2b2b2b")

    ax.text(2.05, 1.32, "文档集合（含 3 篇）", ha="center", va="center", fontsize=8.8,
            color=GREY, style="italic")

    arrow(ax, (3.86, 2.9), (4.55, 2.9), color=TEAL, lw=1.8)
    ax.text(4.20, 3.22, "分词", ha="center", fontsize=8.6, color=TEAL)
    ax.text(4.20, 2.56, "计数", ha="center", fontsize=8.6, color=TEAL)

    # 右侧词典 + 倒排表
    x0, x1, x2, x3 = 4.66, 7.10, 7.78, 11.05
    rows = [
        ("倒排索引", "2", "D1:1, D3:1"),
        ("中文分词", "2", "D2:1, D3:1"),
        ("搜索引擎", "1", "D1:1"),
        ("检索", "1", "D2:1"),
        ("质量", "1", "D2:1"),
    ]
    head_y = 4.62
    ax.add_patch(plt.Rectangle((x0, head_y - 0.34), x3 - x0, 0.68, facecolor=NAVY,
                               edgecolor=NAVY, zorder=3))
    ax.text((x0 + x1) / 2 - 0.02, head_y, "词典（词项）", ha="center", va="center",
            fontsize=9.2, color="white", fontweight="bold", zorder=4)
    ax.text((x1 + x2) / 2, head_y, "df", ha="center", va="center", fontsize=9.0,
            color="white", fontweight="bold", zorder=4)
    ax.text((x2 + x3) / 2, head_y, "倒排表（文档号:词频）", ha="center", va="center",
            fontsize=9.2, color="white", fontweight="bold", zorder=4)

    for i, (term, df, post) in enumerate(rows):
        y = 3.94 - i * 0.66
        if i % 2 == 0:
            ax.add_patch(plt.Rectangle((x0, y - 0.33), x3 - x0, 0.66, facecolor="#f5f7fa",
                                       edgecolor="none", zorder=2))
        ax.text(x0 + 0.14, y, term, ha="left", va="center", fontsize=9.2, color="#1a1a1a", zorder=4)
        ax.text((x1 + x2) / 2, y, df, ha="center", va="center", fontsize=9.0, color=GREY, zorder=4)
        ax.text(x2 + 0.16, y, post, ha="left", va="center", fontsize=8.8, color=TEAL, zorder=4)

    for xv in (x0, x1, x2, x3):
        ax.plot([xv, xv], [3.94 - 4 * 0.66 - 0.33, head_y + 0.34], color="#b9c3cc", lw=1.0)
    for i in range(6):
        yv = 3.94 + 0.33 - i * 0.66
        ax.plot([x0, x3], [yv, yv], color="#d5dbe2", lw=0.9)

    ax.text(x2 + 0.16, 0.86, "位置信息另存（支持短语查询）", fontsize=8.0, color=GREY, ha="left")

    # 查询路径
    box(ax, 4.66, 0.18, 6.39, 0.52,
        "查询“中文分词” → 词典定位 → 取 D2、D3 倒排表求交 → 命中 2 篇",
        fc="#eef6f7", ec=TEAL, fs=9.0, tc="#1c4a54")

    plt.tight_layout()
    fig.savefig(OUT / "fig-inverted.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 图 7 BM25 公式
def fig_bm25():
    plt.rcParams["mathtext.fontset"] = "stix"
    fig, ax = plt.subplots(figsize=(7.8, 3.15))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.2)
    ax.axis("off")

    ax.text(5.0, 3.62, "BM25 相关性打分（Lucene 默认相似度）", ha="center", va="center",
            fontsize=10.2, color=NAVY, fontweight="bold")

    f1 = (r"$\mathrm{score}(D,Q)=\sum_{i=1}^{n}\mathrm{IDF}(q_i)\cdot"
          r"\frac{f(q_i,D)\cdot(k_1+1)}{f(q_i,D)+k_1\left(1-b+b\cdot\frac{|D|}{\mathrm{avgdl}}\right)}$")
    ax.text(5.0, 2.72, f1, ha="center", va="center", fontsize=14.5, color="#1a1a1a")

    f2 = r"$\mathrm{IDF}(q_i)=\ln\left(1+\frac{N-n_i+0.5}{n_i+0.5}\right)$"
    ax.text(5.0, 1.62, f2, ha="center", va="center", fontsize=13.0, color="#1a1a1a")

    ax.plot([0.55, 9.45], [1.06, 1.06], color="#d5dbe2", lw=1.0)
    ax.text(0.55, 0.72, "k1 = 1.2：词频饱和速度", ha="left", va="center", fontsize=8.4, color=GREY)
    ax.text(0.55, 0.38, "b = 0.75：长度归一化强度", ha="left", va="center", fontsize=8.4, color=GREY)
    ax.text(4.55, 0.72, "ni：含该词项的文档数", ha="left", va="center", fontsize=8.4, color=GREY)
    ax.text(4.55, 0.38, "IDF 抑制高频词、放大稀有词", ha="left", va="center", fontsize=8.4, color=GREY)
    ax.text(8.35, 0.72, "分数按词项求和", ha="left", va="center", fontsize=8.4, color=GREY)
    ax.text(8.35, 0.38, "字段间再乘权重", ha="left", va="center", fontsize=8.4, color=GREY)

    plt.tight_layout()
    fig.savefig(OUT / "fig-bm25.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_real():
    """真实站点语料（ruanyifeng.com，80 页）的规模效率与预处理分布。"""
    real = ROOT / "data-real"
    rows = list(csv.DictReader((real / "out/bench-index.csv").open(encoding="utf-8-sig")))
    docs = [int(r["文档数"]) for r in rows]
    total = [float(r["总耗时ms"]) for r in rows]
    per = [float(r["单篇耗时ms"]) for r in rows]
    size = [float(r["索引体积KB"]) for r in rows]

    fig, axes = plt.subplots(1, 2, figsize=(7.9, 3.45))

    ax = axes[0]
    bars = ax.bar([str(d) for d in docs], total, width=0.5, color=NAVY, alpha=0.85, zorder=3)
    for b, v in zip(bars, total):
        ax.text(b.get_x() + b.get_width() / 2, v + 35, f"{v:.0f}", ha="center", fontsize=9.2, color=NAVY)
    ax.set_ylim(0, max(total) * 1.32)
    ax.set_ylabel("建索引总耗时 / ms", fontsize=10)
    ax.set_xlabel("文档数（真实网页）", fontsize=10)
    ax2 = ax.twinx()
    ax2.plot([str(d) for d in docs], per, marker="o", color=AMBER, lw=1.8, ms=5, zorder=4)
    # 只标注首尾两点，避免中间两点数值标签互相重叠；中间值见图 10 与表 9
    for i, (x, v) in enumerate(zip([str(d) for d in docs], per)):
        if i not in (0, len(per) - 1):
            continue
        dx, ha = (11, "left") if i == 0 else (-11, "right")
        ax2.annotate(f"{v:.1f}", (x, v), textcoords="offset points",
                     xytext=(dx, 9), ha=ha, va="bottom",
                     fontsize=9, color=AMBER, zorder=6,
                     bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.85))
    ax2.set_ylim(0, max(per) * 1.5)
    ax2.set_ylabel("单篇耗时 / ms", fontsize=10, color=AMBER)
    ax2.tick_params(axis="y", colors=AMBER)
    ax.set_title("(a) 真实语料的建索引耗时", fontsize=11, color=NAVY, pad=8)
    ax.grid(axis="y", ls=":", color="#c9d2da", zorder=0)
    ax.set_axisbelow(True)

    # (b) 噪声占比与正文长度的散点
    rows = list(csv.DictReader((real / "out/perdoc.csv").open(encoding="utf-8-sig")))
    xs = [int(r["textChars"]) for r in rows]
    ys = [float(r["noise"]) * 100 for r in rows]
    ax = axes[1]
    ax.scatter(xs, ys, s=26, color=TEAL, alpha=0.72, edgecolors="white", linewidths=0.7, zorder=3)
    ys_sorted = sorted(ys)
    med = (ys_sorted[len(ys)//2] + ys_sorted[(len(ys)-1)//2]) / 2
    ax.axhline(med, ls="--", lw=1.1, color=ACCENT, zorder=2)
    ax.text(12600, med + 3.2, f"中位数 {med:.0f}%", ha="center", fontsize=9, color=ACCENT)
    # 标注两个极端页
    box_style = dict(boxstyle="round,pad=0.3", fc="white", ec="#d5dbe2", lw=0.6, alpha=0.95)
    ax.annotate("分类索引页\n18 482 字 / 噪声 1%", xy=(18100, 1.6), xytext=(13100, 33),
                fontsize=8.6, color=GREY, ha="center", va="center", bbox=box_style,
                arrowprops=dict(arrowstyle="->", color=GREY, lw=0.8, shrinkA=3, shrinkB=3,
                                connectionstyle="arc3,rad=-0.2"))
    ax.annotate("联系页\n118 字 / 噪声 11%", xy=(340, 10.6), xytext=(4900, 7),
                fontsize=8.6, color=GREY, ha="center", va="center", bbox=box_style,
                arrowprops=dict(arrowstyle="->", color=GREY, lw=0.8, shrinkA=3, shrinkB=4))
    ax.set_xlim(-800, 20000)
    ax.set_ylim(0, 80)
    ax.set_xlabel("正文长度 / 字", fontsize=10)
    ax.set_ylabel("噪声占比 / %", fontsize=10)
    ax.set_title("(b) 80 页真实网页的噪声占比分布", fontsize=11, color=NAVY, pad=8)
    ax.grid(ls=":", color="#c9d2da", zorder=0)
    ax.set_axisbelow(True)

    for a in axes:
        a.spines["top"].set_visible(False)
    plt.tight_layout()
    fig.savefig(OUT / "fig-real.png", dpi=220, bbox_inches="tight")
    plt.close(fig)
    print("fig-real.png")


def pad_to_ratio(name, ratio=1.28, bg="white"):
    """给竖版插图补左右白边，使其在固定版心宽度下的高度更小（Word 中所有图都被拉到 16cm 宽）。"""
    from PIL import Image
    path = OUT / name
    im = Image.open(path).convert("RGB")
    w, h = im.size
    if w / h >= ratio:
        return
    target_w = int(h * ratio)
    canvas = Image.new("RGB", (target_w, h), bg)
    canvas.paste(im, ((target_w - w) // 2, 0))
    canvas.save(path)
    print(f"{name} padded -> {canvas.size}")


if __name__ == "__main__":
    fig_architecture()
    fig_flow()
    fig_bench()
    fig_noise()
    fig_modes()
    fig_real()
    pad_to_ratio("fig-flow.png")
    fig_inverted()
    fig_bm25()
    for p in sorted(OUT.glob("*.png")):
        print(p.name, round(p.stat().st_size / 1024, 1), "KB")
