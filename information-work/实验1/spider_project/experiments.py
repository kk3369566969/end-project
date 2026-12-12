# -*- coding: utf-8 -*-
"""
experiments.py - 批量运行四组实验，保存控制台日志与结构化结果
实验1：三个真实网站抓取性能对比
实验2：并发线程数对吞吐量的影响
实验3：页面大小限定（只抓 <= 60KB 的页面）
实验4：只抓图片（网络蜘蛛定制）
"""
import contextlib
import io
import json
import os
import sys
import time

from spider import CrawlConfig, Spider

OUT = os.path.join("output", "data")
LOGS = os.path.join("output", "logs")
os.makedirs(OUT, exist_ok=True)
os.makedirs(LOGS, exist_ok=True)

RESULTS = []
if os.path.exists(os.path.join(OUT, "results.json")):
    try:
        RESULTS = json.load(open(os.path.join(OUT, "results.json"), encoding="utf-8"))
    except Exception:
        RESULTS = []


class Tee(io.TextIOBase):
    """同时写控制台与文件，便于事后截图。"""

    def __init__(self, *streams):
        self.streams = streams

    def write(self, s):
        for st in self.streams:
            st.write(s)
        return len(s)

    def flush(self):
        for st in self.streams:
            st.flush()


def run(tag, cmdline, **kw):
    """执行一次抓取，返回汇总字典。"""
    cfg = CrawlConfig(tag=tag, out_dir=OUT, quiet=False, **kw)
    buf = io.StringIO()
    print("\n" + "=" * 86)
    print(f"$ python spider.py {cmdline}")
    print("=" * 86)
    t0 = time.time()
    with contextlib.redirect_stdout(Tee(sys.stdout, buf)):
        sm = Spider(cfg).run()
    sm["cmdline"] = cmdline
    sm["wall"] = round(time.time() - t0, 2)
    with open(os.path.join(LOGS, f"{tag}.log"), "w", encoding="utf-8") as f:
        f.write(f"$ python spider.py {cmdline}\n" + "=" * 86 + "\n")
        f.write(buf.getvalue())
    RESULTS.append(sm)
    RESULTS[:] = [r for r in RESULTS if r["tag"] != tag or r is sm]
    with open(os.path.join(OUT, "results.json"), "w", encoding="utf-8") as f:
        json.dump(RESULTS, f, ensure_ascii=False, indent=2)
    return sm


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"

    # ---------------- 实验1：三站点性能 ----------------
    if which in ("all", "e1"):
        sites = [
            ("e1_people", "https://www.people.com.cn",
             "--seeds https://www.people.com.cn --max-pages 120 --max-depth 4 --threads 8 --tag e1_people"),
            ("e1_tsinghua", "https://www.tsinghua.edu.cn",
             "--seeds https://www.tsinghua.edu.cn --max-pages 120 --max-depth 4 --threads 8 --tag e1_tsinghua"),
            ("e1_python", "https://www.python.org",
             "--seeds https://www.python.org --max-pages 120 --max-depth 4 --threads 8 --tag e1_python"),
        ]
        for tag, seed, cmd in sites:
            run(tag, cmd, seeds=[seed], max_pages=120, max_depth=4,
                threads=8, save_dir=os.path.join("output", "pages", tag))

    # ---------------- 实验2：并发度对比 ----------------
    if which in ("all", "e2"):
        for n in (1, 2, 4, 8, 16):
            tag = f"e2_t{n}"
            cmd = (f"--seeds https://www.python.org --max-pages 60 --max-depth 3 "
                   f"--threads {n} --tag {tag}")
            run(tag, cmd, seeds=["https://www.python.org"], max_pages=60,
                max_depth=3, threads=n, save_dir="")

    # ---------------- 实验3：页面大小限定 ----------------
    if which in ("all", "e3"):
        run("e3_size60",
            "--seeds https://www.people.com.cn --max-pages 120 --max-depth 4 "
            "--threads 8 --max-size 60 --tag e3_size60",
            seeds=["https://www.people.com.cn"], max_pages=120, max_depth=4,
            threads=8, max_page_size=60, save_dir="")

    # ---------------- 实验4：只抓图片 ----------------
    if which in ("all", "e4"):
        run("e4_image",
            "--seeds https://www.people.com.cn --mode image --max-images 40 "
            "--threads 1 --tag e4_image",
            seeds=["https://www.people.com.cn"], mode="image", max_images=40,
            save_dir="")

    print("\n全部实验完成，结果见 output/data/results.json")


if __name__ == "__main__":
    main()
