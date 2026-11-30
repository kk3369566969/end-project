# -*- coding: utf-8 -*-
"""批量抓取实验：多个入口页面 × 不同线程数，汇总性能数据。"""
import json, os, sys, subprocess
import crawl_exp as CE

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = r'D://CrawlOut'

RUNS = [
    ('hubu_t1',  'http://www.hubu.edu.cn/', 'hubu.edu.cn', 1,  45),
    ('hubu_t5',  'http://www.hubu.edu.cn/', 'hubu.edu.cn', 5,  45),
    ('hubu_t10', 'http://www.hubu.edu.cn/', 'hubu.edu.cn', 10, 45),
    ('hubu_scope', 'http://www.hubu.edu.cn/', 'hubu.edu.cn/yhtd', 5, 30),
]

def main():
    only = sys.argv[1:] or None
    for key, url, filt, th, dur in RUNS:
        if only and key not in only:
            continue
        print('=== RUN', key, url, 'threads', th, flush=True)
        rc = CE.main(key, url, filt, os.path.join(OUT, key), th, dur)
        print('    rc=', rc, flush=True)

if __name__ == '__main__':
    main()
