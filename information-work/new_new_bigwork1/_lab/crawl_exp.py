# -*- coding: utf-8 -*-
"""驱动 NetCrawler (MFC GUI) 完成一次抓取实验，并采集真实性能数据与截图。"""
import os, sys, time, json, glob, subprocess
import ctypes
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()

import win32gui, win32con, win32api, win32process
from PIL import ImageGrab, Image, ImageOps

MAIN_TITLE = 'NetCrawler'
ID_BTN_NEW = 1003; ID_EDIT_BEGINURL = 1004; ID_EDIT_LOCALDIR = 1005
ID_EDIT_FILEBEGIN = 1006; ID_EDIT_THREADMAX = 1007; ID_EDIT_PROJECTNAME = 1009
ID_EDIT_URLFITER = 1014; ID_CHECK_CH = 1017; ID_BTN_STOP = 1010
ID_EDIT_STATUS = 1002

EXE = r'D:\work\end-project\information-work\new_new_bigwork1\Crawler\Release\NetCrawler.exe'
WIN = (1390, 40, 1110, 790)   # x, y, w, h


def find_main():
    acc = []
    def cb(h, a):
        if win32gui.IsWindowVisible(h) and win32gui.GetWindowText(h) == MAIN_TITLE:
            a.append(h)
    win32gui.EnumWindows(cb, acc)
    return acc[0] if acc else None


def place(h):
    x, y, w, hh = WIN
    win32gui.ShowWindow(h, win32con.SW_RESTORE)
    win32gui.MoveWindow(h, x, y, w, hh, True)
    try:
        win32gui.SetForegroundWindow(h)
    except Exception:
        pass
    time.sleep(0.6)


def shot_window(h, path, pad=12):
    """把窗口临时置顶后按屏幕区域截取，保证不被其它窗口遮挡。"""
    r = win32gui.GetWindowRect(h)
    win32gui.SetWindowPos(h, win32con.HWND_TOPMOST, 0, 0, 0, 0,
                          win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_SHOWWINDOW)
    time.sleep(0.45)
    r = win32gui.GetWindowRect(h)
    im = ImageGrab.grab(bbox=(r[0], r[1], r[2], r[3]))
    win32gui.SetWindowPos(h, win32con.HWND_NOTOPMOST, 0, 0, 0, 0,
                          win32con.SWP_NOMOVE | win32con.SWP_NOSIZE)
    im = ImageOps.expand(im, border=pad, fill='white')
    im.save(path)
    return im.size


def child_ids(h):
    out = []
    def cb(ch, a):
        a.append((win32gui.GetDlgCtrlID(ch), win32gui.GetClassName(ch), win32gui.GetWindowText(ch)))
    win32gui.EnumChildWindows(h, cb, out)
    return out


def dialogs_of(pid, exclude=(), main_hwnd=None):
    """列出该进程的模态对话框。主窗口本身也是 #32770，需要排除。"""
    acc = []
    def cb(h, a):
        if h == main_hwnd or not win32gui.IsWindowVisible(h):
            return
        if win32gui.GetClassName(h) != '#32770':
            return
        _, p = win32process.GetWindowThreadProcessId(h)
        if p == pid and win32gui.GetWindowText(h) not in exclude:
            a.append(h)
    win32gui.EnumWindows(cb, acc)
    return acc


def click_ok(hwnd):
    """MFC 消息框的“确定”按钮 ID 为 2，需按控件枚举点击。"""
    btns = []
    def cb(ch, a):
        if win32gui.GetClassName(ch) == 'Button':
            a.append(ch)
    win32gui.EnumChildWindows(hwnd, cb, btns)
    for b in btns:
        if win32gui.GetWindowText(b) in ('确定', 'OK'):
            click(b)
            return True
    if btns:
        click(btns[0]); return True
    return False


def click(hwnd):
    win32gui.PostMessage(hwnd, win32con.BM_CLICK, 0, 0)


def settext(d, cid, txt):
    win32gui.SendMessage(win32gui.GetDlgItem(d, cid), win32con.WM_SETTEXT, 0, txt)


def grab_text_via_clipboard(hwnd, tries=4):
    """用 EM_SETSEL + WM_COPY 把控件全文复制到剪贴板再读回（跨进程安全）。"""
    import win32clipboard
    for _ in range(tries):
        win32gui.SendMessage(hwnd, 0x00B1, 0, -1)      # EM_SETSEL 全选
        time.sleep(0.3)
        win32gui.SendMessage(hwnd, win32con.WM_COPY, 0, 0)
        time.sleep(0.6)
        for _ in range(12):
            try:
                win32clipboard.OpenClipboard()
            except Exception:
                time.sleep(0.25); continue
            try:
                if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_UNICODETEXT):
                    t = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
                elif win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_TEXT):
                    t = win32clipboard.GetClipboardData(win32clipboard.CF_TEXT).decode('gbk', 'ignore')
                else:
                    t = ''
            finally:
                win32clipboard.CloseClipboard()
            if t:
                win32gui.SendMessage(hwnd, 0x00B1, -1, -1)   # 取消选中
                return t
            time.sleep(0.25)
    return ''


def count_out(d):
    fs = [f for f in os.listdir(d) if f.endswith('.txt')]
    tot = sum(os.path.getsize(os.path.join(d, f)) for f in fs)
    return len(fs), tot


def main(site_key, url, filt, outdir, threads, dur):
    os.makedirs(outdir, exist_ok=True)
    for f in glob.glob(os.path.join(outdir, '*')):
        try:
            os.remove(f)
        except Exception:
            pass

    proc = subprocess.Popen([EXE], cwd=os.path.dirname(EXE))
    h = None
    for _ in range(40):
        time.sleep(0.4)
        h = find_main()
        if h:
            break
    if not h:
        print('NO MAIN WINDOW'); return 2
    place(h)
    _, pid = win32process.GetWindowThreadProcessId(h)

    shot_window(h, 'shot_%s_00_main.png' % site_key)

    # 1) 新建工程
    click(win32gui.GetDlgItem(h, ID_BTN_NEW))
    d = None
    for _ in range(20):
        time.sleep(0.4)
        cand = [x for x in dialogs_of(pid, main_hwnd=h) if win32gui.GetWindowText(x) == '新建工程']
        if cand:
            d = cand[0]; break
    if not d:
        print('NO PROJECT DIALOG'); proc.kill(); return 3

    settext(d, ID_EDIT_PROJECTNAME, site_key)
    settext(d, ID_EDIT_BEGINURL, url)
    settext(d, ID_EDIT_LOCALDIR, outdir.replace('/', '\\'))
    settext(d, ID_EDIT_FILEBEGIN, '1')
    settext(d, ID_EDIT_THREADMAX, str(threads))
    settext(d, ID_EDIT_URLFITER, filt)
    win32gui.SendMessage(win32gui.GetDlgItem(d, ID_CHECK_CH), win32con.BM_SETCHECK,
                         win32con.BST_CHECKED, 0)
    try:
        win32gui.SetForegroundWindow(d)
    except Exception:
        pass
    time.sleep(0.8)
    shot_window(d, 'shot_%s_01_project.png' % site_key)
    print('PROJECT DIALOG:', [c for c in child_ids(d) if c[0] in
                              (1004, 1005, 1006, 1007, 1009, 1014)])

    win32gui.PostMessage(d, win32con.WM_COMMAND, win32con.IDOK, 0)
    time.sleep(2.0)

    # 2) “选择URL作为起点”消息框
    bs = dialogs_of(pid, main_hwnd=h)
    if bs:
        try:
            win32gui.SetForegroundWindow(bs[0])
        except Exception:
            pass
        time.sleep(0.6)
        shot_window(h, 'shot_%s_02_msgbox.png' % site_key)
        click_ok(bs[0])
        time.sleep(1.0)

    # 3) 抓取，按 2s 采样
    t0 = time.time()
    samples = []
    stopped_by = 'time'
    while True:
        el = time.time() - t0
        if el > dur:
            break
        n, sz = count_out(outdir)
        samples.append([round(el, 1), n, sz])
        if 4.0 <= el <= 6.5 and not os.path.exists('shot_%s_03_running.png' % site_key):
            shot_window(h, 'shot_%s_03_running.png' % site_key)
        if dialogs_of(pid, main_hwnd=h):
            stopped_by = 'queue_empty'
            break
        time.sleep(2.0)
    el = time.time() - t0

    # 4) 停止
    if not dialogs_of(pid, main_hwnd=h):
        click(win32gui.GetDlgItem(h, ID_BTN_STOP))
    for _ in range(12):
        time.sleep(0.5)
        if dialogs_of(pid, main_hwnd=h):
            break
    bs = dialogs_of(pid, main_hwnd=h)
    if bs:
        try:
            win32gui.SetForegroundWindow(bs[0])
        except Exception:
            pass
        time.sleep(0.6)
        shot_window(h, 'shot_%s_04_done.png' % site_key)
        click_ok(bs[0])
        time.sleep(1.2)

    time.sleep(1.0)
    n, sz = count_out(outdir)
    samples.append([round(time.time() - t0, 1), n, sz])
    shot_window(h, 'shot_%s_05_final.png' % site_key)

    log = grab_text_via_clipboard(win32gui.GetDlgItem(h, ID_EDIT_STATUS))
    win32gui.SendMessage(win32gui.GetDlgItem(h, ID_EDIT_STATUS), 0x00B1, -1, -1)
    ok = log.count('Download successfully')
    bad = log.count('Download failed')
    with open('log_%s.txt' % site_key, 'w', encoding='utf-8') as f:
        f.write(log)
    files = []
    min_t = None
    for f in sorted(os.listdir(outdir)):
        if not f.endswith('.txt'):
            continue
        fp = os.path.join(outdir, f)
        st = os.stat(fp)
        files.append([f, st.st_size, round(st.st_mtime, 3)])
        min_t = st.st_mtime if min_t is None else min(min_t, st.st_mtime)
    for it in files:
        it.append(round(it[2] - min_t, 3) if min_t else 0)
    res = dict(site=site_key, url=url, filter=filt, threads=threads, dur=round(el, 2),
               files=n, bytes=sz, ok=ok, fail=bad, stopped_by=stopped_by,
               files_detail=files, samples=samples)
    with open('res_%s.json' % site_key, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k not in ('samples', 'files_detail')}, ensure_ascii=False))
    try:
        proc.terminate(); time.sleep(0.6); proc.kill()
    except Exception:
        pass
    return 0


if __name__ == '__main__':
    a = sys.argv[1:]
    sys.exit(main(a[0], a[1], a[2], a[3], int(a[4]), int(a[5])))
