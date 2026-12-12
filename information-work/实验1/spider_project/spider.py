# -*- coding: utf-8 -*-
"""
SpiderLab - 网络爬虫实验系统
=============================
实验一：网络爬虫工具的使用与定制

本模块实现一个可配置的通用网络爬虫，包含：
    1. URL 前沿队列（UrlFrontier）与去重
    2. 下载器（Downloader）：HTTP 抓取、超时重试、编码识别
    3. 解析器（PageParser）：链接抽取、图片抽取
    4. 过滤器（PageFilter）：同域过滤、扩展名过滤、页面大小限定
    5. 调度器（Spider）：多线程 BFS 调度、性能统计
    6. 统计器（Metrics）：逐页记录耗时、字节数、状态码

用法示例：
    python spider.py --seeds https://www.python.org --max-pages 100 --threads 8
    python spider.py --seeds https://www.python.org --max-pages 100 --max-size 60
    python spider.py --seeds https://www.python.org --mode image --max-images 40
"""

import argparse
import csv
import os
import random
import re
import threading
import time
from dataclasses import dataclass, field
from queue import Queue, Empty
from urllib.parse import urljoin, urldefrag, urlparse

import requests
from bs4 import BeautifulSoup

# --------------------------------------------------------------------------
# 常量：常见静态资源扩展名（HTML 模式下不作为页面抓取）
# --------------------------------------------------------------------------
BINARY_EXT = {
    ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".ico",
    ".css", ".js", ".pdf", ".zip", ".rar", ".7z", ".doc", ".docx",
    ".xls", ".xlsx", ".ppt", ".pptx", ".mp3", ".mp4", ".avi", ".rmvb",
    ".exe", ".apk", ".woff", ".woff2", ".ttf", ".eot",
}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}

UA_POOL = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.0 Safari/605.1.15",
]


# --------------------------------------------------------------------------
# 1. 配置对象
# --------------------------------------------------------------------------
@dataclass
class CrawlConfig:
    """爬虫运行参数集合，所有实验变量都通过该对象注入。"""
    seeds: list = field(default_factory=list)      # 种子 URL
    max_pages: int = 100                            # 最大抓取页面数
    max_depth: int = 3                              # 最大抓取深度
    threads: int = 8                                # 并发线程数
    timeout: float = 10.0                            # 单请求超时（秒）
    delay: float = 0.05                              # 每线程请求间隔（秒）
    retry: int = 2                                   # 失败重试次数
    max_page_size: int = 0                           # 页面大小上限（KB），0 表示不限制
    mode: str = "html"                               # html / image
    max_images: int = 60                             # image 模式下的图片上限
    same_domain: bool = True                         # 是否限定同域抓取
    save_dir: str = "output/pages"                    # 页面落盘目录
    out_dir: str = "output/data"                      # 统计输出目录
    tag: str = "run"                                 # 运行标签
    quiet: bool = False                              # 是否精简控制台输出


# --------------------------------------------------------------------------
# 2. URL 前沿队列：多线程安全 + 去重
# --------------------------------------------------------------------------
class UrlFrontier:
    """
    URL 前沿（Frontier）。
    内部使用 Queue 保证线程安全，使用 set + 锁实现 URL 规范化去重。
    """

    def __init__(self):
        self._queue = Queue()
        self._seen = set()
        self._lock = threading.Lock()
        self._active = 0          # 正在处理中的任务数（用于判断结束）

    @staticmethod
    def normalize(url):
        """URL 规范化：去掉 #fragment，统一小写 scheme/host。"""
        url, _ = urldefrag(url.strip())
        p = urlparse(url)
        if p.scheme not in ("http", "https"):
            return None
        return f"{p.scheme}://{p.netloc.lower()}{p.path or '/'}" + \
               (f"?{p.query}" if p.query else "")

    def push(self, url, depth):
        """入队；返回 True 表示该 URL 首次出现。"""
        url = self.normalize(url)
        if not url:
            return False
        with self._lock:
            if url in self._seen:
                return False
            self._seen.add(url)
            self._active += 1
        self._queue.put((url, depth))
        return True

    def pop(self, timeout=1.0):
        """出队；队列空且无在途任务时返回 (None, None)。"""
        try:
            item = self._queue.get(timeout=timeout)
            return item
        except Empty:
            with self._lock:
                if self._active == 0:
                    return None, None
            return self.pop(timeout)

    def done(self):
        """标记一个任务处理完毕。"""
        with self._lock:
            self._active -= 1

    def size(self):
        return self._queue.qsize()

    def seen_count(self):
        return len(self._seen)


# --------------------------------------------------------------------------
# 3. 过滤器：同域 / 扩展名 / 页面大小
# --------------------------------------------------------------------------
class PageFilter:
    """决定一个 URL 是否值得下载，是"网络蜘蛛定制"的主要挂载点。"""

    def __init__(self, cfg: CrawlConfig):
        self.cfg = cfg
        # 站点后缀：www.people.com.cn -> people.com.cn，允许其所有子域
        self.suffixes = {self._site(s) for s in cfg.seeds}
        self.stat = {"binary": 0, "offsite": 0, "toolarge": 0,
                     "bad_url": 0, "dup": 0}

    @staticmethod
    def _site(url):
        host = urlparse(url).netloc.lower().split(":")[0]
        return host[4:] if host.startswith("www.") else host

    def allow_url(self, url):
        p = urlparse(url)
        if p.scheme not in ("http", "https"):
            self.stat["bad_url"] += 1
            return False
        host = p.netloc.lower().split(":")[0]
        if self.cfg.same_domain:
            in_site = any(host == s or host.endswith("." + s) for s in self.suffixes)
            if not in_site:
                self.stat["offsite"] += 1
                return False
        ext = os.path.splitext(p.path.lower())[1]
        if self.cfg.mode == "html" and ext in BINARY_EXT:
            self.stat["binary"] += 1
            return False
        if self.cfg.mode == "image" and ext not in IMAGE_EXT:
            self.stat["binary"] += 1
            return False
        return True

    def allow_size(self, nbytes):
        """页面大小限定：超过 max_page_size(KB) 的响应被丢弃。"""
        limit = self.cfg.max_page_size * 1024
        if limit and nbytes > limit:
            self.stat["toolarge"] += 1
            return False
        return True


# --------------------------------------------------------------------------
# 4. 下载器：负责 HTTP 交互
# --------------------------------------------------------------------------
class Downloader:
    """
    基于 requests.Session 的下载器。
    每个工作线程持有独立 Session（连接复用 + 线程安全）。
    """

    def __init__(self, cfg: CrawlConfig):
        self.cfg = cfg
        self.local = threading.local()

    def _session(self):
        s = getattr(self.local, "session", None)
        if s is None:
            s = requests.Session()
            s.headers.update({
                "User-Agent": random.choice(UA_POOL),
                "Accept": "text/html,application/xhtml+xml,image/webp,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                "Connection": "keep-alive",
            })
            s.max_redirects = 5
            self.local.session = s
        return s

    def fetch(self, url, limit_bytes=0):
        """
        抓取单个 URL，返回 dict：
            {url, ok, status, bytes, ms, ctype, text/raw, error}
        limit_bytes > 0 时启用"页面大小限定"：
            先看 Content-Length，超限则不读响应体（真正节省带宽）；
            若无 Content-Length，则读完后再按实际长度判断。
        """
        t0 = time.perf_counter()
        last_err = ""
        for attempt in range(self.cfg.retry + 1):
            try:
                r = self._session().get(url, timeout=self.cfg.timeout, stream=True)
                cl = r.headers.get("Content-Length")
                if limit_bytes and cl and cl.isdigit() and int(cl) > limit_bytes:
                    r.close()
                    return {"url": url, "ok": False, "status": r.status_code,
                            "bytes": int(cl), "ctype": "", "raw": b"",
                            "error": "超过大小限制(Content-Length)",
                            "ms": round((time.perf_counter() - t0) * 1000, 1)}
                raw = r.content                     # 读取完整响应体
                ms = (time.perf_counter() - t0) * 1000
                ok = r.status_code == 200 and len(raw) > 0
                res = {
                    "url": url, "ok": ok, "status": r.status_code,
                    "bytes": len(raw), "ms": round(ms, 1),
                    "ctype": r.headers.get("Content-Type", "").split(";")[0],
                    "raw": raw, "error": "" if ok else f"HTTP {r.status_code}",
                }
                return res
            except requests.exceptions.Timeout:
                last_err = "Timeout"
            except requests.exceptions.SSLError:
                last_err = "SSL/证书错误"
            except requests.exceptions.ConnectionError:
                last_err = "ConnectionError"
            except requests.exceptions.TooManyRedirects:
                last_err = "TooManyRedirects"
            except Exception as e:                  # 兜底，保证线程不崩
                last_err = type(e).__name__
            time.sleep(0.3 * (attempt + 1))         # 退避重试
        ms = (time.perf_counter() - t0) * 1000
        return {"url": url, "ok": False, "status": 0, "bytes": 0,
                "ms": round(ms, 1), "ctype": "", "raw": b"", "error": last_err}


# --------------------------------------------------------------------------
# 5. 解析器：链接与图片抽取
# --------------------------------------------------------------------------
class PageParser:
    """HTML 解析器：把字节流解码为文本，再抽取链接/图片。"""

    TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)
    LINK_RE = re.compile(r'href=["\']([^"\'>\s]+)["\']', re.I)

    @staticmethod
    def decode(raw, resp_encoding=None):
        """三级编码识别：HTTP 头 -> meta charset -> 启发式猜测。"""
        for enc in (resp_encoding, "utf-8", "gb18030"):
            if not enc:
                continue
            try:
                return raw.decode(enc, errors="strict"), enc
            except (UnicodeDecodeError, LookupError):
                continue
        return raw.decode("utf-8", errors="replace"), "utf-8(replace)"

    def parse_html(self, html, base_url):
        """返回 (title, links, images)。解析失败时退化为正则抽取。"""
        title, links, images = "", [], []
        try:
            soup = BeautifulSoup(html, "lxml")
            if soup.title and soup.title.string:
                title = soup.title.string.strip()[:120]
            for a in soup.find_all("a", href=True):
                href = a["href"].strip()
                if href and not href.startswith(("javascript:", "mailto:", "#")):
                    links.append(urljoin(base_url, href))
            for img in soup.find_all("img"):
                src = img.get("src") or img.get("data-original") or img.get("data-src")
                if src:
                    images.append(urljoin(base_url, src.strip()))
        except Exception:
            m = self.TITLE_RE.search(html)
            title = m.group(1).strip()[:120] if m else ""
            links = [urljoin(base_url, h) for h in self.LINK_RE.findall(html)]
        return title, links, images


# --------------------------------------------------------------------------
# 6. 统计器
# --------------------------------------------------------------------------
class Metrics:
    """逐页记录 + 汇总，最终写出 CSV 与汇总 JSON。"""

    def __init__(self):
        self.rows = []
        self.lock = threading.Lock()

    def add(self, row):
        with self.lock:
            self.rows.append(row)

    def summary(self, elapsed):
        ok = [r for r in self.rows if r["status"] == 200 and not r["error"]]
        flt = [r for r in self.rows if str(r["error"]).startswith("超过大小")]
        fail = [r for r in self.rows if r not in ok and r not in flt]
        total_bytes = sum(r["bytes"] for r in self.rows)
        ok_bytes = sum(r["bytes"] for r in ok)
        lat = sorted(r["ms"] for r in ok) or [0]
        n = max(len(self.rows), 1)
        return {
            "requests": len(self.rows),
            "success": len(ok),
            "fail": len(fail),
            "filtered_count": len(flt),
            "filtered_bytes": sum(r["bytes"] for r in flt),
            "success_rate": round(len(ok) / n * 100, 2),
            "total_bytes": total_bytes,
            "avg_page_kb": round(ok_bytes / len(ok) / 1024, 1) if ok else 0,
            "elapsed_s": round(elapsed, 2),
            "pages_per_sec": round(len(ok) / elapsed, 2) if elapsed else 0,
            "pages_per_min": round(len(ok) / elapsed * 60, 1) if elapsed else 0,
            "avg_ms": round(sum(lat) / len(lat), 1),
            "p95_ms": round(lat[int(len(lat) * 0.95) - 1], 1) if len(lat) > 1 else lat[0],
        }

    def dump(self, out_dir, tag):
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, f"{tag}_pages.csv")
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=["seq", "depth", "url", "status",
                                              "bytes", "ms", "title", "error"])
            w.writeheader()
            for r in self.rows:
                w.writerow({k: r.get(k, "") for k in w.fieldnames})
        return path


# --------------------------------------------------------------------------
# 7. 调度器：多线程 BFS
# --------------------------------------------------------------------------
class Spider:
    """爬虫主控：负责线程池调度、页面处理、结果落盘。"""

    def __init__(self, cfg: CrawlConfig):
        self.cfg = cfg
        self.frontier = UrlFrontier()
        self.flt = PageFilter(cfg)
        self.dl = Downloader(cfg)
        self.parser = PageParser()
        self.metrics = Metrics()
        self.counter = 0
        self.counter_lock = threading.Lock()
        self.stop = False
        self.t0 = 0.0
        self.images = []
        self._keys = set()                      # 内容级去重键（忽略 scheme）

    @staticmethod
    def _page_key(url):
        """同一 host + 路径视为同一页面，避免 http/https 重复抓取。"""
        p = urlparse(url)
        return p.netloc.lower() + p.path + ("?" + p.query if p.query else "")

    # ---------------- 日志 ----------------
    def log(self, msg):
        if not self.cfg.quiet:
            print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

    # ---------------- 单页处理 ----------------
    def _handle(self, url, depth):
        key = self._page_key(url)
        with self.counter_lock:
            if key in self._keys:
                self.flt.stat["dup"] += 1
                return
            self._keys.add(key)
        # 页面大小限定：种子页（depth 0）豁免，否则入口页被丢弃将导致整个抓取中断
        limit = self.cfg.max_page_size * 1024 if (depth > 0 and self.cfg.mode == "html") else 0
        res = self.dl.fetch(url, limit_bytes=limit)
        if res["ok"] and limit and not self.flt.allow_size(res["bytes"]):
            res["ok"] = False
            res["error"] = f"超过大小限制(>{self.cfg.max_page_size}KB)"

        title, links, imgs = "", [], []
        if res["ok"] and self.cfg.mode == "html" and "html" in res["ctype"]:
            html, enc = self.parser.decode(res["raw"])
            title, links, imgs = self.parser.parse_html(html, url)
            if self.cfg.save_dir:
                self._save_page(url, html)

        # 把新链接压入前沿
        if depth < self.cfg.max_depth and links:
            for link in links[:120]:                 # 单页链接数上限，防止爆炸
                if self.flt.allow_url(link):
                    self.frontier.push(link, depth + 1)

        # 记录
        with self.counter_lock:
            self.counter += 1
            seq = self.counter
        row = {"seq": seq, "depth": depth, "url": url,
               "status": res["status"] if res["ok"] else (res["status"] or 0),
               "bytes": res["bytes"], "ms": res["ms"],
               "title": title, "error": res["error"]}
        self.metrics.add(row)
        flag = "OK " if res["ok"] else ("FLT" if res["error"].startswith("超过大小") else "ERR")
        self.log(f"#{seq:03d} d{depth} {flag} {res['status']:>3} "
                 f"{res['bytes']:>8,}B {res['ms']:>7.1f}ms  {url[:78]}")

    def _save_page(self, url, html):
        """页面落盘：用 URL 的 MD5 命名，避免文件名冲突。"""
        try:
            os.makedirs(self.cfg.save_dir, exist_ok=True)
            name = str(abs(hash(url)))[:16] + ".html"
            with open(os.path.join(self.cfg.save_dir, name), "w",
                      encoding="utf-8", errors="ignore") as f:
                f.write(f"<!-- {url} -->\n{html}")
        except Exception:
            pass

    # ---------------- 工作线程 ----------------
    def _worker(self):
        while not self.stop:
            with self.counter_lock:
                if self.counter >= self.cfg.max_pages:
                    self.stop = True
                    return
            url, depth = self.frontier.pop()
            if url is None:
                return
            try:
                self._handle(url, depth)
            except Exception as e:
                self.log(f"[worker] 异常 {type(e).__name__}: {url[:60]}")
            finally:
                self.frontier.done()
                with self.counter_lock:
                    reached = self.counter >= self.cfg.max_pages
                if reached:
                    self.stop = True
                if self.cfg.delay:
                    time.sleep(self.cfg.delay)

    # ---------------- 图片模式 ----------------
    def run_image(self):
        """只抓图片：先解析种子页拿到 <img>，再逐个下载并统计。"""
        pool = []
        for seed in self.cfg.seeds:
            res = self.dl.fetch(seed)
            if not res["ok"]:
                self.log(f"种子页失败 {seed} -> {res['error']}")
                continue
            html, enc = self.parser.decode(res["raw"])
            title, links, imgs = self.parser.parse_html(html, seed)
            self.log(f"解析 {seed} -> 图片 {len(imgs)} 个 (编码 {enc})")
            pool.extend(imgs)
        pool = [u for u in dict.fromkeys(pool) if self.flt.allow_url(u)]
        self.log(f"去重后候选图片 {len(pool)} 个，开始下载（上限 {self.cfg.max_images}）")
        os.makedirs(os.path.join(self.cfg.out_dir, "images"), exist_ok=True)
        for i, u in enumerate(pool[:self.cfg.max_images], 1):
            res = self.dl.fetch(u)
            if res["ok"] and self.cfg.max_page_size and \
                    not self.flt.allow_size(res["bytes"]):
                res["ok"], res["error"] = False, "超过大小限制"
            if res["ok"]:
                ext = os.path.splitext(urlparse(u).path)[1].lower() or ".jpg"
                with open(os.path.join(self.cfg.out_dir, "images",
                                       f"img_{i:03d}{ext}"), "wb") as f:
                    f.write(res["raw"])
            with self.counter_lock:
                self.counter += 1
            self.metrics.add({"seq": i, "depth": 1, "url": u,
                              "status": res["status"] if res["ok"] else 0,
                              "bytes": res["bytes"], "ms": res["ms"],
                              "title": os.path.basename(urlparse(u).path)[:50],
                              "error": res["error"]})
            self.log(f"IMG#{i:03d} {'OK ' if res['ok'] else 'ERR'} "
                     f"{res['bytes']:>8,}B {res['ms']:>7.1f}ms {u[:70]}")
            time.sleep(self.cfg.delay)

    # ---------------- 主入口 ----------------
    def run(self):
        self.t0 = time.perf_counter()
        if self.cfg.mode == "image":
            self.run_image()
        else:
            for s in self.cfg.seeds:
                self.frontier.push(s, 0)
            workers = [threading.Thread(target=self._worker, daemon=True)
                       for _ in range(self.cfg.threads)]
            for w in workers:
                w.start()
            for w in workers:
                w.join()
        elapsed = time.perf_counter() - self.t0

        sm = self.metrics.summary(elapsed)
        sm.update({"tag": self.cfg.tag, "mode": self.cfg.mode,
                   "threads": self.cfg.threads,
                   "max_page_size_kb": self.cfg.max_page_size,
                   "max_pages": self.cfg.max_pages,
                   "filtered": dict(self.flt.stat),
                   "url_seen": self.frontier.seen_count()})
        csv_path = self.metrics.dump(self.cfg.out_dir, self.cfg.tag)

        self.log("-" * 78)
        self.log(f"完成：请求 {sm['requests']} 次，成功 {sm['success']}，"
                 f"过滤 {sm['filtered_count']}，失败 {sm['fail']}，"
                 f"成功率 {sm['success_rate']}%")
        self.log(f"总耗时 {sm['elapsed_s']}s，吞吐 {sm['pages_per_sec']} 页/秒 "
                 f"({sm['pages_per_min']} 页/分)，平均 {sm['avg_page_kb']} KB/页")
        self.log(f"平均延迟 {sm['avg_ms']}ms，P95 {sm['p95_ms']}ms，"
                 f"过滤统计 {sm['filtered']}")
        self.log(f"明细已写入 {csv_path}")
        return sm


# --------------------------------------------------------------------------
# 8. 命令行入口
# --------------------------------------------------------------------------
def build_argparser():
    ap = argparse.ArgumentParser(description="SpiderLab 网络爬虫实验程序")
    ap.add_argument("--seeds", nargs="+", required=True, help="种子 URL")
    ap.add_argument("--max-pages", type=int, default=100)
    ap.add_argument("--max-depth", type=int, default=3)
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--timeout", type=float, default=10.0)
    ap.add_argument("--delay", type=float, default=0.05)
    ap.add_argument("--retry", type=int, default=2)
    ap.add_argument("--max-size", type=int, default=0, help="页面大小上限(KB)")
    ap.add_argument("--mode", choices=["html", "image"], default="html")
    ap.add_argument("--max-images", type=int, default=60)
    ap.add_argument("--all-domain", action="store_true", help="允许跨域抓取")
    ap.add_argument("--tag", default="run")
    ap.add_argument("--out", default="output/data")
    ap.add_argument("--pages-dir", default="output/pages")
    ap.add_argument("--quiet", action="store_true")
    return ap


def main():
    a = build_argparser().parse_args()
    cfg = CrawlConfig(
        seeds=a.seeds, max_pages=a.max_pages, max_depth=a.max_depth,
        threads=a.threads, timeout=a.timeout, delay=a.delay, retry=a.retry,
        max_page_size=a.max_size, mode=a.mode, max_images=a.max_images,
        same_domain=not a.all_domain, save_dir=a.pages_dir,
        out_dir=a.out, tag=a.tag, quiet=a.quiet,
    )
    Spider(cfg).run()


if __name__ == "__main__":
    main()
