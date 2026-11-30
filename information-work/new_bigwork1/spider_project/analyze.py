# -*- coding: utf-8 -*-
"""
analyze.py - 统计分析与图表生成
读取 output/data 下的抓取明细，生成实验报告所需的全部图表与汇总数据。
"""
import csv
import json
import os
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 160
plt.rcParams["savefig.bbox"] = "tight"

DATA = "output/data"
CHART = "output/charts"
os.makedirs(CHART, exist_ok=True)

C_MAIN = "#2E5C8A"
C_ACC = "#C0504D"
C_GRN = "#4F8165"
C_GRAY = "#8C8C8C"
PALETTE = ["#2E5C8A", "#C0504D", "#4F8165", "#8064A2", "#E3A857", "#7F7F7F"]


def load(tag):
    path = os.path.join(DATA, f"{tag}_pages.csv")
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def style(ax, title, xlabel="", ylabel=""):
    ax.set_title(title, fontsize=12, pad=10, fontweight="bold") if title else None
    ax.set_xlabel(xlabel, fontsize=9.5)
    ax.set_ylabel(ylabel, fontsize=9.5)
    ax.tick_params(labelsize=9)
    ax.grid(axis="y", ls="--", lw=0.6, alpha=0.45)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def stats(rows):
    ok = [r for r in rows if r["status"] == "200" and not r["error"]]
    flt = [r for r in rows if "大小限制" in r["error"]]
    return {
        "n": len(rows), "ok": len(ok), "fail": len(rows) - len(ok) - len(flt),
        "filtered": len(flt),
        "filtered_kb": round(sum(int(r["bytes"]) for r in flt) / 1024, 1),
        "filtered_avg_kb": round(sum(int(r["bytes"]) for r in flt) / max(len(flt), 1) / 1024, 1),
        "bytes": sum(int(r["bytes"]) for r in rows),
        "avg_kb": round(sum(int(r["bytes"]) for r in ok) / max(len(ok), 1) / 1024, 1),
        "max_kb": round(max((int(r["bytes"]) for r in ok), default=0) / 1024, 1),
        "min_kb": round(min((int(r["bytes"]) for r in ok), default=0) / 1024, 1),
        "hosts": len({r["url"].split("/")[2] for r in rows}),
        "depth": Counter(r["depth"] for r in rows),
        "errors": Counter(r["error"] for r in rows if r["error"]),
    }


def fig_sites(res):
    tags = ["e1_people", "e1_tsinghua", "e1_python"]
    names = ["人民网\n(people.com.cn)", "清华大学\n(tsinghua.edu.cn)", "Python 官网\n(python.org)"]
    pps = [r["pages_per_sec"] for r in res]
    ppm = [r["pages_per_min"] for r in res]
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    b = ax.bar(names, pps, width=0.5, color=PALETTE[:3], edgecolor="white")
    for rect, v, pm in zip(b, pps, ppm):
        ax.text(rect.get_x() + rect.get_width() / 2, v + 0.6,
                f"{v} 页/秒\n({pm} 页/分)", ha="center", fontsize=8.5)
    style(ax, "", "", "吞吐量（页/秒）")
    ax.set_ylim(0, max(pps) * 1.35)
    fig.savefig(os.path.join(CHART, "fig1_throughput_sites.png"))
    plt.close(fig)


def fig_size(res):
    tags = ["人民网", "清华大学", "Python 官网"]
    avg = [r["avg_page_kb"] for r in res]
    mb = [round(r["total_bytes"] / 1048576, 2) for r in res]
    fig, ax = plt.subplots(figsize=(6.6, 3.3))
    x = range(len(tags))
    b1 = ax.bar([i - 0.19 for i in x], avg, width=0.36, color=C_MAIN, label="平均页面大小(KB)")
    ax2 = ax.twinx()
    b2 = ax2.bar([i + 0.19 for i in x], mb, width=0.36, color=C_ACC, label="下载总量(MB)")
    ax.set_xticks(list(x))
    ax.set_xticklabels(tags)
    for r, v in zip(b1, avg):
        ax.text(r.get_x() + r.get_width() / 2, v + 1, f"{v}", ha="center", fontsize=8.5)
    for r, v in zip(b2, mb):
        ax2.text(r.get_x() + r.get_width() / 2, v + 0.1, f"{v}", ha="center", fontsize=8.5)
    style(ax, "", "", "平均页面大小（KB）")
    ax2.set_ylabel("下载总量（MB）", fontsize=9.5)
    ax2.tick_params(labelsize=9)
    ax2.spines["top"].set_visible(False)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=8.5, loc="upper right", frameon=False)
    fig.savefig(os.path.join(CHART, "fig2_size_sites.png"))
    plt.close(fig)


def fig_latency(res):
    names = ["人民网", "清华大学", "Python 官网"]
    avg = [r["avg_ms"] for r in res]
    p95 = [r["p95_ms"] for r in res]
    fig, ax = plt.subplots(figsize=(6.6, 3.2))
    x = range(len(names))
    ax.bar([i - 0.19 for i in x], avg, width=0.36, color=C_MAIN, label="平均响应时间")
    ax.bar([i + 0.19 for i in x], p95, width=0.36, color=C_GRN, label="P95 响应时间")
    ax.set_xticks(list(x))
    ax.set_xticklabels(names)
    for i, (a, p) in enumerate(zip(avg, p95)):
        ax.text(i - 0.19, a + 12, f"{a:.0f}", ha="center", fontsize=8.5)
        ax.text(i + 0.19, p + 12, f"{p:.0f}", ha="center", fontsize=8.5)
    style(ax, "", "", "响应时间（毫秒）")
    ax.legend(fontsize=8.5, frameon=False)
    ax.set_ylim(0, max(p95) * 1.3)
    fig.savefig(os.path.join(CHART, "fig3_latency.png"))
    plt.close(fig)


def fig_threads(bench):
    th = [b["threads"] for b in bench]
    tp = [b["pages_per_sec"] for b in bench]
    lat = [b["avg_ms"] for b in bench]
    fig, ax = plt.subplots(figsize=(6.8, 3.5))
    ax.plot(th, tp, "o-", color=C_MAIN, lw=2, ms=6, label="吞吐量（页/秒）")
    for x, y in zip(th, tp):
        ax.annotate(f"{y}", (x, y), textcoords="offset points", xytext=(0, 8),
                    ha="center", fontsize=8.5)
    ax2 = ax.twinx()
    ax2.plot(th, lat, "s--", color=C_ACC, lw=1.6, ms=5, label="平均延迟（ms）")
    ax.set_xscale("log", base=2)
    ax.set_xticks(th)
    ax.set_xticklabels([str(t) for t in th])
    style(ax, "", "线程数", "吞吐量（页/秒）")
    ax2.set_ylabel("平均延迟（毫秒）", fontsize=9.5)
    ax2.tick_params(labelsize=9)
    ax2.spines["top"].set_visible(False)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=8.5, loc="upper left", frameon=False)
    fig.savefig(os.path.join(CHART, "fig4_threads.png"))
    plt.close(fig)


def fig_depth(tags, names):
    depths = ["0", "1", "2"]
    data = {n: [stats(load(t))["depth"].get(d, 0) for d in depths]
            for t, n in zip(tags, names)}
    fig, ax = plt.subplots(figsize=(6.4, 3.1))
    bottom = [0] * len(depths)
    for i, (n, vals) in enumerate(data.items()):
        ax.bar(depths, vals, bottom=bottom, color=PALETTE[i], label=n, width=0.5)
        bottom = [b + v for b, v in zip(bottom, vals)]
    if len(names) == 1:
        pass
    ax.set_xticklabels(["深度 0\n(种子页)", "深度 1", "深度 2"])
    style(ax, "", "抓取深度", "页面数")
    ax.legend(fontsize=8.5, frameon=False)
    fig.savefig(os.path.join(CHART, "fig5_depth.png"))
    plt.close(fig)


def fig_fail(rows_all):
    errs = Counter()
    for rows in rows_all:
        for r in rows:
            if r["error"]:
                errs[r["error"]] += 1
    if not errs:
        return
    labels = list(errs.keys())
    vals = [errs[k] for k in labels]
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    b = ax.barh(labels, vals, color=[C_ACC, "#E3A857", C_GRAY, "#8064A2", C_GRN][:len(labels)],
                height=0.5)
    for rect, v in zip(b, vals):
        ax.text(v + 0.15, rect.get_y() + rect.get_height() / 2, str(v),
                va="center", fontsize=9)
    ax.invert_yaxis()
    style(ax, "图 6  抓取失败原因统计（三个站点合计）", "失败次数", "")
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", ls="--", lw=0.6, alpha=0.45)
    fig.savefig(os.path.join(CHART, "fig6_fail.png"))
    plt.close(fig)


def fig_lat_hist(tags, names):
    """三站点响应时间分布直方图（展示长尾）。"""
    fig, ax = plt.subplots(figsize=(6.8, 3.3))
    info = {}
    for tag, name, c in zip(tags, names, PALETTE):
        ms = [float(r["ms"]) for r in load(tag) if r["status"] == "200" and not r["error"]]
        ms_sorted = sorted(ms)
        info[name] = {
            "n": len(ms),
            "gt1s": round(sum(1 for x in ms if x > 1000) / len(ms) * 100, 1),
            "gt3s": round(sum(1 for x in ms if x > 3000) / len(ms) * 100, 1),
            "med": round(ms_sorted[len(ms_sorted) // 2], 1),
        }
        ax.hist([min(x, 2500) for x in ms], bins=32, range=(0, 2500),
                color=c, alpha=0.55, label=f"{name}（中位 {info[name]['med']:.0f} ms）")
    ax.set_xlabel("响应时间（毫秒，超过 2500 ms 的样本归入最后一组）", fontsize=9)
    ax.set_ylabel("页面数", fontsize=9)
    ax.set_title("")
    ax.grid(axis="y", ls="--", lw=0.6, alpha=0.45)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(fontsize=8, frameon=False)
    fig.savefig(os.path.join(CHART, "fig9_lat_hist.png"))
    plt.close(fig)
    return info


def fig_size_filter(base, filt):
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.0))
    ax = axes[0]
    vals = [filt["avg_kb"], filt["filtered_avg_kb"]]
    b = ax.bar(["保留页面\n(≤60KB)", "被过滤页面\n(>60KB)"], vals,
               width=0.45, color=[C_GRN, C_ACC])
    for r, v in zip(b, vals):
        ax.text(r.get_x() + r.get_width() / 2, v + 2, f"{v} KB", ha="center", fontsize=9)
    style(ax, "(a) 两类页面的平均大小", "", "KB")

    ax = axes[1]
    kept = round(filt["bytes"] / 1024 / 1024 - filt["filtered_kb"] / 1024, 2)
    drop = round(filt["filtered_kb"] / 1024, 2)
    b = ax.bar(["保留页面的数据量", "被过滤的数据量"], [kept, drop],
               width=0.45, color=[C_GRN, C_ACC])
    for r, v in zip(b, [kept, drop]):
        ax.text(r.get_x() + r.get_width() / 2, v + 0.1, f"{v} MB", ha="center", fontsize=9)
    style(ax, "(b) 本次抓取的数据量构成", "", "MB")
    fig.savefig(os.path.join(CHART, "fig7_size_filter.png"))
    plt.close(fig)


def fig_image(rows):
    sizes = [int(r["bytes"]) / 1024 for r in rows if r["status"] == "200"]
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.0))
    ax = axes[0]
    ax.hist(sizes, bins=12, color=C_MAIN, edgecolor="white")
    style(ax, "(a) 图片大小分布", "图片大小（KB）", "数量")
    ax = axes[1]
    s = sorted(sizes)
    cum = []
    tot = sum(s)
    acc = 0
    for v in s:
        acc += v
        cum.append(acc / tot * 100)
    ax.plot(range(1, len(s) + 1), cum, "-", color=C_ACC, lw=2)
    ax.fill_between(range(1, len(s) + 1), cum, alpha=0.15, color=C_ACC)
    style(ax, "(b) 累计下载量占比", "图片序号（按大小升序）", "累计占比（%）")
    ax.set_ylim(0, 105)
    fig.savefig(os.path.join(CHART, "fig8_image.png"))
    plt.close(fig)


def fig_arch():
    """爬虫总体架构示意图。"""
    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    def box(x, y, w, h, text, fc="#EAF0F6", ec=C_MAIN, fs=9):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.12",
                           fc=fc, ec=ec, lw=1.2)
        ax.add_patch(p)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)

    def arrow(x1, y1, x2, y2, text="", ls="-"):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                     mutation_scale=12, lw=1.1, color="#555555",
                                     ls=ls, shrinkA=2, shrinkB=2))
        if text:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.16, text, fontsize=7.5,
                    ha="center", color="#555555")

    ax.set_title("")
    box(0.3, 3.4, 1.9, 1.1, "种子 URL\n(Seeds)")
    box(2.6, 3.4, 2.1, 1.1, "URL 前沿队列\nUrlFrontier\n(去重 + 深度控制)")
    box(5.1, 3.4, 1.9, 1.1, "调度器\nSpider\n(线程池)")
    box(7.4, 4.3, 2.2, 1.0, "下载器\nDownloader\n(HTTP/重试/编码)")
    box(7.4, 2.4, 2.2, 1.0, "解析器\nPageParser\n(链接/图片抽取)")
    box(5.1, 1.0, 1.9, 1.1, "过滤器\nPageFilter\n(同域/类型/大小)")
    box(2.6, 1.0, 2.1, 1.1, "统计器\nMetrics\n(字节/耗时/状态)")
    box(0.3, 1.0, 1.9, 1.1, "本地存储\nHTML / CSV\n/ 图片")

    arrow(2.2, 3.95, 2.6, 3.95)
    arrow(4.7, 3.95, 5.1, 3.95)
    arrow(6.6, 4.05, 7.4, 4.6)
    arrow(7.9, 4.3, 7.9, 3.4, "", ls=":")
    arrow(7.4, 2.75, 6.6, 3.6)
    arrow(6.05, 3.4, 6.05, 2.1, "记录")
    arrow(5.1, 1.55, 4.7, 1.55)
    arrow(2.6, 1.55, 2.2, 1.55)
    arrow(3.9, 2.1, 3.9, 3.4, "过滤后的 URL 入队", )
    fig.savefig(os.path.join(CHART, "fig0_arch.png"))
    plt.close(fig)


def main():
    res = {r["tag"]: r for r in json.load(open(os.path.join(DATA, "results.json"), encoding="utf-8"))}
    bench = json.load(open(os.path.join(DATA, "bench_threads.json"), encoding="utf-8"))
    e1 = [res["e1_people"], res["e1_tsinghua"], res["e1_python"]]

    fig_arch()
    fig_sites(e1)
    fig_size(e1)
    fig_latency(e1)
    fig_threads(bench)

    depth_rows = [load("e1_people"), load("e1_tsinghua"), load("e1_python")]
    fig_depth(["e1_people", "e1_tsinghua", "e1_python"], ["人民网", "清华大学", "Python 官网"])
    lat_info = fig_lat_hist(["e1_people", "e1_tsinghua", "e1_python"],
                            ["人民网", "清华大学", "Python 官网"])
    print("latency dist:", json.dumps(lat_info, ensure_ascii=False))

    base, filt = stats(load("e1_people")), stats(load("e3_size60"))
    fig_size_filter(base, filt)
    fig_image(load("e4_image"))

    # 输出报告中要引用的汇总数字
    summary = {"e1": {}, "bench": bench, "e3": {}, "e4": {}}
    for r in e1:
        s = stats(load(r["tag"]))
        r2 = dict(r)
        r2.update({"hosts": s["hosts"], "depth": dict(s["depth"]),
                   "errors": dict(s["errors"]), "max_kb": s["max_kb"],
                   "min_kb": s["min_kb"], "total_mb": round(r["total_bytes"] / 1048576, 2)})
        summary["e1"][r["tag"]] = r2
    summary["e3"] = dict(res["e3_size60"])
    summary["e3"].update({
        "kept": filt["ok"], "filtered": filt["filtered"],
        "filtered_avg_kb": filt["filtered_avg_kb"],
        "filtered_mb": round(filt["filtered_kb"] / 1024, 2),
        "kept_avg_kb": filt["avg_kb"],
        "total_mb": round(res["e3_size60"]["total_bytes"] / 1048576, 2),
        "base_avg_kb": base["avg_kb"],
        "base_total_mb": round(base["bytes"] / 1048576, 2),
        "base_over60": len([r for r in load("e1_people") if int(r["bytes"]) > 60 * 1024]),
    })
    e4 = res["e4_image"]
    imgs = load("e4_image")
    sizes = sorted(int(r["bytes"]) / 1024 for r in imgs if r["status"] == "200")
    summary["e4"] = dict(e4)
    summary["e4"].update({
        "count": len(imgs), "total_mb": round(e4["total_bytes"] / 1048576, 3),
        "avg_kb": e4["avg_page_kb"], "max_kb": round(sizes[-1], 1),
        "min_kb": round(sizes[0], 1),
        "sum_kb": round(sum(sizes), 1),
        "top5_share": round(sum(sizes[-5:]) / sum(sizes) * 100, 1),
    })
    with open(os.path.join(DATA, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
