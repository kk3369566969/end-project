import win32gui, win32con, win32api, time
from PIL import ImageGrab

def find(title_kw='NetCrawler'):
    acc=[]
    def cb(h,a):
        if win32gui.IsWindowVisible(h) and title_kw in win32gui.GetWindowText(h):
            a.append(h)
    win32gui.EnumWindows(cb, acc)
    return acc

def focus(h, x=60, y=60):
    win32gui.ShowWindow(h, win32con.SW_RESTORE)
    win32gui.MoveWindow(h, x, y, 900, 700, True)
    try:
        win32gui.SetForegroundWindow(h)
    except Exception as e:
        print('fg fail', e)
    time.sleep(0.6)

def shot(h, path, pad=4):
    r = win32gui.GetWindowRect(h)
    im = ImageGrab.grab(bbox=(r[0]-pad, r[1]-pad-30, r[2]+pad, r[3]+pad))
    im.save(path)
    return im.size

def controls(h):
    out=[]
    def cb(ch, a):
        cls = win32gui.GetClassName(ch)
        txt = win32gui.GetWindowText(ch)
        rid = win32api.GetDlgItem if False else None
        out.append((ch, cls, txt, win32gui.GetWindowRect(ch)))
    win32gui.EnumChildWindows(h, cb, out)
    return out
