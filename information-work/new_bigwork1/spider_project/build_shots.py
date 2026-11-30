# -*- coding: utf-8 -*-
"""build_shots.py - 批量生成报告所需的代码截图与运行截图"""
import os

from make_images import render_code, render_terminal

BASE = os.path.dirname(os.path.abspath(__file__))
SHOT = os.path.join(BASE, "output", "shots")
LOG = os.path.join(BASE, "output", "logs")
SRC = open(os.path.join(BASE, "spider.py"), encoding="utf-8").read()

os.makedirs(SHOT, exist_ok=True)


def compose(log_path, out, head=8, tail=10, extra=None, title=None, width=1480):
    """把日志截成"开头 + 省略号 + 结尾"，渲染成一张终端截图。"""
    with open(log_path, encoding="utf-8") as f:
        lines = [l.rstrip("\n") for l in f]
    cmd = lines[0] if lines and lines[0].startswith("$") else ""
    body = lines[1:] if cmd else lines
    body = [l for l in body if l.strip() != ""]
    if tail and len(body) > head + tail:
        body = body[:head] + ["   …… （中间输出省略） ……"] + body[-tail:]
    tmp = os.path.join(SHOT, "_tmp.txt")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(([cmd] if cmd else []) + body) + "\n")
    render_terminal(tmp, out, width=width, max_lines=200,
                    title=title or os.path.basename(log_path))
    os.remove(tmp)
    return out


def main():
    # ---- 关键代码截图 ----
    codes = [
        (95, 128, "code_1_frontier.png", "spider.py  —  UrlFrontier 的规范化与入队出队"),
        (154, 186, "code_2_filter.png", "spider.py  —  PageFilter 的同站与大小判定"),
        (214, 248, "code_3_download.png", "spider.py  —  Downloader.fetch 请求与大小预判"),
        (385, 416, "code_4_handle.png", "spider.py  —  Spider._handle 页面处理流程"),
        (460, 493, "code_5_image.png", "spider.py  —  run_image 图片抓取模式"),
        (385, 400, "code_6_size.png", "spider.py  —  页面大小限定的关键代码"),
    ]
    for a, b, name, title in codes:
        p = render_code(SRC, a, b, os.path.join(SHOT, name), title=title)
        print("code ->", p)

    # ---- 运行截图 ----
    runs = [
        ("e1_people.log", "shot_e1_people.png", 7, 9, "运行：抓取人民网（8 线程 / 120 页）"),
        ("e1_tsinghua.log", "shot_e1_tsinghua.png", 6, 9, "运行：抓取清华大学主页（8 线程 / 120 页）"),
        ("e1_python.log", "shot_e1_python.png", 6, 9, "运行：抓取 python.org（8 线程 / 120 页）"),
        ("e3_size60.log", "shot_e3_size.png", 6, 12, "运行：限定只抓 ≤60KB 的页面"),
        ("e4_image.log", "shot_e4_image.png", 6, 12, "运行：只抓图片模式（--mode image）"),
        ("bench_threads.log", "shot_bench.png", 12, 8, "运行：并发度基准测试（固定 60 个 URL）"),
    ]
    for log, out, h, t, title in runs:
        p = compose(os.path.join(LOG, log), os.path.join(SHOT, out), h, t, title=title)
        print("run  ->", p)


if __name__ == "__main__":
    main()
