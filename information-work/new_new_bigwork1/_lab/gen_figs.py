# -*- coding: utf-8 -*-
"""生成实验报告用的插图：代码片段图 + 网络蜘蛛流程图。"""
import os, re
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fig')
os.makedirs(OUT, exist_ok=True)

MONO = r'C:\Windows\Fonts\consola.ttf'
CJK = r'C:\Windows\Fonts\simsun.ttc'
UI = r'C:\Windows\Fonts\msyh.ttc'

BG = (252, 252, 253)
FG = (34, 38, 45)
GUT = (150, 158, 170)
CMT = (106, 153, 85)
KW = (0, 92, 197)
STR = (163, 21, 21)
NUM = (9, 134, 173)
PP = (120, 80, 160)

CPP_KW = set('''bool void int UINT DWORD BOOL TRUE FALSE if else while for return break continue
try catch throw delete new const static class public private struct NULL LPVOID BYTE CString
CFile FILE OR'''.split())


def seg(s):
    """把一行切成 (文本, 类型) 序列：code / cjk / cmt。"""
    cut = len(s)
    for mark in ('//', '/*'):
        j = s.find(mark)
        if j != -1:
            cut = min(cut, j)
    out = []

    def push(text, typ):
        if not text:
            return
        if out and out[-1][1] == typ:
            out[-1] = (out[-1][0] + text, typ)
        else:
            out.append((text, typ))

    for ch in s[:cut]:
        push(ch, 'cjk' if ord(ch) > 127 else 'code')
    for ch in s[cut:]:
        push(ch, 'cmt')
    return out


def split_code_run(text):
    """code 段内再按 字符串/数字/关键字 上色。"""
    res = []
    for m in re.finditer(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|\b\d+\b|\b[A-Za-z_]\w*\b|[^\w"]+', text):
        t = m.group(0)
        if t.startswith('"') or t.startswith("'"):
            res.append((t, 'str'))
        elif t.isdigit():
            res.append((t, 'num'))
        elif t in CPP_KW:
            res.append((t, 'kw'))
        else:
            res.append((t, 'code'))
    return res


def render_code(lines, path, size=17, pad=22, gutter=True, title=None):
    lines = [l.replace(chr(9), '    ') for l in lines]
    fm = ImageFont.truetype(MONO, size)
    fc = ImageFont.truetype(CJK, size)
    if title:
        ft = ImageFont.truetype(UI, size - 1)
    lh = int(size * 1.62)
    # 计算宽度
    def width(s):
        w = 0
        for ch in s:
            w += fc.getlength(ch) if ord(ch) > 127 else fm.getlength(ch)
        return w
    gw = fm.getlength('0000') + 16 if gutter else 0
    maxw = max(width(l) for l in lines)
    tw = max(maxw, width(title) if title else 0)
    W = int(tw + pad * 2 + gw)
    H = int(lh * len(lines) + pad * 2 + (38 if title else 0))
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, H - 1], outline=(226, 230, 236))
    y = pad
    if title:
        d.rectangle([0, 0, W, 36], fill=(241, 243, 246))
        d.text((14, 8), title, font=ft, fill=(70, 78, 90))
        d.line([0, 36, W, 36], fill=(226, 230, 236))
        y = 36 + pad - 6
    for idx, line in enumerate(lines):
        x = pad
        if gutter:
            d.text((pad, y), '%d' % (idx + 1), font=fm, fill=GUT)
            x = pad + gw
        for txt, typ in seg(line):
            if typ == 'cjk' or typ == 'cmt':
                if typ == 'cmt':
                    d.text((x, y), txt, font=fc, fill=CMT)
                    x += fc.getlength(txt)
                else:
                    d.text((x, y), txt, font=fc, fill=FG)
                    x += fc.getlength(txt)
            else:
                for t2, k in split_code_run(txt):
                    col = {'str': STR, 'num': NUM, 'kw': KW}.get(k, FG)
                    f = fm
                    d.text((x, y), t2, font=f, fill=col)
                    x += f.getlength(t2)
        y += lh
    im.save(path)
    return im.size


# ---------------------------------------------------------------- 代码片段
S_FINDURL = ['	i=str_Line.Find(mark);',
             '	//if this line doesn\'t contain a URL',
             '	if(i==-1)continue;',
             '	//filter the URL contained in this line',
             '	str_Line=str_Line.Mid(i+4);',
             '	str_Line.TrimLeft();',
             '	if(str_Line[0]==\'=\')',
             '		str_Line=str_Line.Mid(1);',
             '	str_Line.TrimLeft();',
             '',
             '	if(str_Line[0]==\'"\' )',
             '	{',
             '		URL_end=str_Line.Find("\\"",1);',
             '		if(URL_end==-1 || URL_end==1)continue;',
             '		str_URL=str_Line.Mid(1,URL_end-1);',
             '	}',
             '	else if(str_Line[0]==\'\\\'\')',
             '	{',
             '		URL_end=str_Line.Find("\\\'",1);',
             '		...']

S_SIZE = ['	//【定制一】先读 Content-Length，超过上限的网页不下载',
          '	DWORD dwContentLen = 0;',
          '	try',
          '	{',
          '		pHttpFile->QueryInfo(HTTP_QUERY_CONTENT_LENGTH|HTTP_QUERY_FLAG_NUMBER,',
          '			(LPVOID)&dwContentLen, NULL, NULL);',
          '	}',
          '	catch(CInternetException *pLenEx)',
          '	{',
          '		pLenEx->Delete();',
          '		dwContentLen = 0;',
          '	}',
          '	if(dwContentLen > MAX_PAGE_SIZE)',
          '	{',
          '		pHttpFile->Close();',
          '		delete pHttpFile;',
          '		pServer->Close();',
          '		delete pServer;',
          '		MyConnect.Close();',
          '		ptr->m_DownData.DeleThread();',
          '		pDlg->Add(URL+"\\r\\nSkipped: larger than MAX_PAGE_SIZE!\\r\\n",0);',
          '		return 0;',
          '	}']

S_IMG = ['#if IMAGE_ONLY',
         '	//【定制二】只抓图片：按二进制原样保存，不再抽取正文',
         '	CString strImgName;',
         '	ptr->m_DownData.GetFileName(strImgName);',
         '	{',
         '		CFile imgFile(strImgName, CFile::modeCreate|CFile::modeWrite|CFile::typeBinary);',
         '		BYTE imgBuf[4096];',
         '		UINT uRead = 0;',
         '		while((uRead = pHttpFile->Read(imgBuf, sizeof(imgBuf))) > 0)',
         '		{',
         '			imgFile.Write(imgBuf, uRead);',
         '		}',
         '	}',
         '	pDlg->Add(URL+"\\r\\nImage saved!\\r\\n",1);',
         '	pDlg->m_ProgressBar.StepIt();',
         '	ptr->m_DownData.DeleThread();',
         '	return 1;',
         '#endif']

S_IMG_FILTER = ['#if IMAGE_ONLY',
                '		//【定制二】只接受图片后缀的链接',
                '		{',
                '			CString strLow=str_URL; strLow.MakeLower();',
                '			if(strLow.Find(".jpg")==-1 && strLow.Find(".jpeg")==-1',
                '				&&strLow.Find(".gif")==-1 && strLow.Find(".png")==-1',
                '				&&strLow.Find(".bmp")==-1 && strLow.Find(".webp")==-1)',
                '				continue;',
                '		}',
                '#endif']

S_LOOP = ['	//【定制三】同一行内的所有 href 都要处理（原码只处理第一个）',
          '	int iPos = 0;',
          '	while(true)',
          '	{',
          '		int i = str_Line.Find(mark, iPos);',
          '		if(i==-1) break;',
          '		iPos = i + 4;',
          '		CString str_URL;',
          '		if(!ParseOneHref(str_Line.Mid(iPos), str_URL)) continue;',
          '		if(str_URL.Find("mailto:")!=-1 || str_URL.Find("#")!=-1) continue;',
          '		if(str_URL.Find("http:")==-1)',
          '		{',
          '			LPTSTR p=new TCHAR[200];',
          '			unsigned long m=200;',
          '			if(!InternetCombineUrl(str_BaseURL,str_URL,p,&m,ICU_BROWSER_MODE))',
          '				continue;',
          '			str_URL=p;',
          '			delete []p;',
          '		}',
          '		if(str_URL.Find(ptr->str_Confine)==-1) continue;',
          '		if(!(ptr->m_DownData.IsExisted(str_URL)))',
          '			ptr->m_DownData.AddURL(str_URL);',
          '	}']


def flow(path):
    W, H = 1080, 1580
    im = Image.new('RGB', (W, H), (255, 255, 255))
    d = ImageDraw.Draw(im)
    fb = ImageFont.truetype(UI, 22)
    fs = ImageFont.truetype(UI, 18)
    ft = ImageFont.truetype(UI, 26)

    def box(x, y, w, h, text, fill=(238, 245, 255), edge=(120, 160, 220), font=None):
        d.rounded_rectangle([x, y, x + w, y + h], radius=10, fill=fill, outline=edge, width=2)
        f = font or fs
        lines = text.split('\n')
        th = sum(int(f.size * 1.35) for _ in lines)
        ty = y + (h - th) // 2
        for ln in lines:
            tw = d.textlength(ln, font=f)
            d.text((x + (w - tw) // 2, ty), ln, font=f, fill=(30, 36, 46))
            ty += int(f.size * 1.35)

    def arrow(x1, y1, x2, y2, label=''):
        d.line([x1, y1, x2, y2], fill=(110, 120, 135), width=2)
        if y2 > y1:
            d.polygon([(x2 - 6, y2 - 9), (x2 + 6, y2 - 9), (x2, y2)], fill=(110, 120, 135))
        else:
            d.polygon([(x2 - 6, y2 + 9), (x2 + 6, y2 + 9), (x2, y2)], fill=(110, 120, 135))
        if label:
            d.text((x1 + 10, (y1 + y2) // 2 - 26), label, font=fs, fill=(90, 98, 110))

    d.text((W // 2 - d.textlength('网络蜘蛛抓取主流程', font=ft) / 2, 24),
           '网络蜘蛛抓取主流程', font=ft, fill=(24, 30, 40))

    cx, bw = W // 2 - 190, 380
    y = 84
    steps = [
        ('① NewProjectDialog 收集参数', '起始URL / 线程数 / 本地目录 / URL过滤串'),
        ('② MainThread::Run() 建立 URL 队列', 'AddURL(起始URL)，按线程数循环取任务'),
        ('③ AfxBeginThread(DownloadFile)', '工作线程从队头 GetCurURL 取一个 URL'),
        ('④ CHttpConnection 发 GET 请求', '成功 200 则继续，301/302 先解析 Location 再重试'),
        ('⑤ 按 Content-Length 判大小', '超过 MAX_PAGE_SIZE 直接丢弃（定制一）'),
        ('⑥ 写盘：正文抽取 或 图片二进制', 'LocalFile / imgFile，图片走 typeBinary（定制二）'),
        ('⑦ FindURL() 抽取新链接', '绝对化 → mailto/# 过滤 → 域名过滤 → 去重'),
        ('⑧ 新 URL 入队，线程计数 -1', 'DeleThread()，队列未空则继续'),
    ]
    for i, (t1, t2) in enumerate(steps):
        box(cx, y, bw, 96, t1 + '\n' + t2, font=fb if i % 2 == 0 else fs)
        if i < len(steps) - 1:
            arrow(cx + bw // 2, y + 96, cx + bw // 2, y + 152)
        y += 152

    # 终止条件说明
    box(cx - 40, y + 6, bw + 80, 88,
        '⑨ 判断 isFull() / IsEmpty() 且活动线程数为 0', fill=(255, 248, 235), edge=(220, 180, 110))
    arrow(cx + bw // 2, y - 56, cx + bw // 2, y + 6)
    box(cx - 40, y + 118, bw + 80, 76,
        '⑩ 弹出“任务完成”，ExitInstance() 恢复按钮',
        fill=(238, 252, 243), edge=(110, 190, 140))
    arrow(cx + bw // 2, y + 94, cx + bw // 2, y + 118)

    im.save(path)


if __name__ == '__main__':
    render_code(S_FINDURL, os.path.join(OUT, 'code_findurl.png'),
                title='MainThread.cpp — FindURL() 中每行只解析第一个 href')
    render_code(S_SIZE, os.path.join(OUT, 'code_size.png'),
                title='定制一：按 Content-Length 限制网页大小（DownloadFile）')
    render_code(S_IMG, os.path.join(OUT, 'code_image.png'),
                title='定制二：只抓图片，按二进制保存')
    render_code(S_IMG_FILTER, os.path.join(OUT, 'code_imgfilter.png'),
                title='定制二：链接后缀过滤')
    render_code(S_LOOP, os.path.join(OUT, 'code_loop.png'),
                title='定制三：一行内循环解析全部 href')
    flow(os.path.join(OUT, 'flow.png'))
    for f in sorted(os.listdir(OUT)):
        print(f, os.path.getsize(os.path.join(OUT, f)))
