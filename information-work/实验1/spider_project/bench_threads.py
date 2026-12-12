# -*- coding: utf-8 -*-
"""
bench_threads.py - 并发度基准测试
固定使用同一组真实 URL（取自 e1_python 抓取结果），只改变线程数，
从而排除"抓取页面集合不同"带来的干扰，得到干净的吞吐量曲线。
"""
import csv
import json
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor

from spider import CrawlConfig, Downloader

OUT = os.path.join("output", "data")
LOGS = os.path.join("output", "logs")


def load_urls(n=60):
    rows = list(csv.DictReader(
        open(os.path.join(OUT, "e1_python_pages.csv"), encoding="utf-8-sig")))
    urls = [r["url"] for r in rows if r["status"] == "200" and "python.org" in r["url"]]
    return urls[:n]


def bench(urls, threads):
    cfg = CrawlConfig(seeds=["https://www.python.org"], threads=threads,
                      timeout=15, retry=1, delay=0, quiet=True)
    dl = Downloader(cfg)
    order = urls[:]
    random.shuffle(order)

    def one(u):
        r = dl.fetch(u)
        return r["ok"], r["ms"], r["bytes"]

    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=threads) as ex:
        rs = list(ex.map(one, order))
    dt = time.perf_counter() - t0
    ok = [r for r in rs if r[0]]
    return {
        "threads": threads, "urls": len(urls), "ok": len(ok),
        "fail": len(urls) - len(ok), "elapsed_s": round(dt, 2),
        "pages_per_sec": round(len(ok) / dt, 2),
        "pages_per_min": round(len(ok) / dt * 60, 1),
        "avg_ms": round(sum(r[1] for r in ok) / max(len(ok), 1), 1),
        "kb": round(sum(r[2] for r in ok) / 1024, 1),
    }


def main():
    urls = load_urls(60)
    print(f"固定 URL 集：{len(urls)} 个（python.org）")
    print("预热：先以 8 线程完整下载一轮，消除 DNS/连接建立与服务器缓存的影响 ...")
    bench(urls, 8)
    out = []
    lines = ["固定 URL 集并发度基准测试（同一组 60 个 URL，仅改变线程数）",
             "=" * 78]
    for n in (1, 2, 4, 8, 16, 32):
        r1, r2 = bench(urls, n), bench(urls, n)
        r = r1 if r1["elapsed_s"] <= r2["elapsed_s"] else r2
        out.append(r)
        msg = (f"threads={n:>2}  成功 {r['ok']:>2}/{r['urls']}  "
               f"耗时 {r['elapsed_s']:>6.2f}s  吞吐 {r['pages_per_sec']:>6.2f} 页/秒 "
               f"({r['pages_per_min']:>6.1f} 页/分)  平均延迟 {r['avg_ms']:>7.1f}ms")
        print(msg)
        lines.append(msg)
    os.makedirs(LOGS, exist_ok=True)
    with open(os.path.join(LOGS, "bench_threads.log"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(OUT, "bench_threads.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
