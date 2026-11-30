# -*- coding: utf-8 -*-
"""复刻 MainThread.cpp 中 FindURL() 的链接提取算法，用于对照原版与改进版的提取能力。

用法: python findurl_replica.py <html文件> <baseURL> <filter> [--all]
  默认按原算法（每行只解析第一个 href）；--all 按改进算法（解析行内全部 href）。
"""
import sys, re
from urllib.parse import urljoin

MARK = 'href'          # 注意：CString::Find 区分大小写


def _url_of(line_from_mark):
    """输入从 'href' 之后开始的字符串，返回 (url, ok)。完全按原代码分支编写。"""
    s = line_from_mark
    s = s.lstrip(' \t\r\n')
    if not s:
        return None
    if s[0] == '=':
        s = s[1:]
    s = s.lstrip(' \t\r\n')
    if not s:
        return None
    if s[0] == '"':
        end = s.find('"', 1)
        if end == -1 or end == 1:
            return None
        return s[1:end]
    if s[0] == "'":
        end = s.find("'", 1)
        if end == -1 or end == 1:
            return None
        return s[1:end]
    i = s.find('>')
    j = s.find(' ')
    if i == -1 and j == -1:
        return None
    if i == -1:
        end = j
    elif j == -1:
        end = i
    else:
        end = min(i, j)
    return s[:end]


def accepts(url, base, confine):
    """复刻原代码中的过滤规则。"""
    if 'mailto:' in url:
        return False
    if '#' in url:
        return False
    if ('.htm' not in url and '.html' not in url and '.shtml' not in url
            and not url.endswith('/')):
        return False
    if 'http:' not in url:
        url = urljoin(base, url)
    if confine not in url:
        return False
    return url


def extract(html, base, confine, mode='v1'):
    lines = html.split('\n')
    seen, out = set(), []
    for line in lines:
        if mode == 'v1':
            i = line.find(MARK)
            if i == -1:
                continue
            u = _url_of(line[i + len(MARK):])
            if u:
                u2 = accepts(u, base, confine)
                if u2 and u2 not in seen:
                    seen.add(u2); out.append(u2)
        else:                                 # 改进：循环处理行内所有 href
            pos = 0
            while True:
                i = line.find(MARK, pos)
                if i == -1:
                    break
                pos = i + len(MARK)
                u = _url_of(line[pos:])
                if not u:
                    continue
                u2 = accepts(u, base, confine)
                if u2 and u2 not in seen:
                    seen.add(u2); out.append(u2)
    return out


if __name__ == '__main__':
    path, base, confine = sys.argv[1], sys.argv[2], sys.argv[3]
    mode = 'v2' if '--all' in sys.argv else 'v1'
    html = open(path, encoding='utf-8', errors='ignore').read()
    res = extract(html, base, confine, mode)
    print('mode=%s  urls=%d' % (mode, len(res)))
    for u in res:
        print(' ', u)
