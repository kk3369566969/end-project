# -*- coding: utf-8 -*-
"""吞吐量压测：本地提供仅含 URL 列表的种子页，抓取对象仍是站点真实页面。"""
import os, re, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))
SEED = '/seed100.html'
PORT = 8765


def build_seed(n=100):
    d = open(os.path.join(BASE, 'sitemap.xml'), encoding='utf-8').read()
    us = [u for u in re.findall(r'<loc>(.*?)</loc>', d) if u.count('/') >= 4]
    us = us[:n]
    rows = ''.join('<a href="%s">%s</a>\n' % (u.replace('https://', 'http://'), u) for u in us)
    html = '<html><head><title>seed</title></head><body>\n%s</body></html>' % rows
    open(os.path.join(BASE, 'seed100.html'), 'w', encoding='utf-8').write(html)
    return len(us)


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split('?')[0] in (SEED, '/'):
            body = open(os.path.join(BASE, 'seed100.html'), 'rb').read()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)
    def log_message(self, *a):
        pass


def serve():
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), H)
    srv.serve_forever()


if __name__ == '__main__':
    n = build_seed(100)
    print('seed urls', n, flush=True)
    threading.Thread(target=serve, daemon=True).start()
    time.sleep(0.8)
    sys.path.insert(0, BASE)
    import crawl_exp as CE
    for key, th, dur in (('thr5', 5, 60), ('thr10', 10, 60)):
        if len(sys.argv) > 1 and sys.argv[1] != key:
            continue
        print('=== ', key, 'threads', th, flush=True)
        CE.main(key, 'http://127.0.0.1:%d%s' % (PORT, SEED), 'xiaolinnote',
                r'D:/CrawlOut/%s' % key, th, dur)
