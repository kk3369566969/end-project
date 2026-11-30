# -*- coding: utf-8 -*-
"""生成《实验一 网络爬虫工具的使用与定制》实验报告 docx。"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from PIL import Image

LAB = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(LAB, 'fig')
OUT = r'D:\work\end-project\information-work\new_new_bigwork1\网络爬虫实验报告-实验一.docx'

HEI = '黑体'
SONG = '宋体'
KAI = '楷体'
MONO = 'Consolas'


# ---------------------------------------------------------------- 基础工具
def set_font(run, name, size=None, bold=None, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color is not None:
        run.font.color.rgb = RGBColor(*color)


def para(doc, text='', size=12, name=SONG, bold=False, align=None,
         first_indent=True, space_before=0, space_after=0, line=1.5):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    if align is not None:
        p.alignment = align
    if first_indent:
        pf.first_line_indent = Pt(size * 2)
    if text:
        r = p.add_run(text)
        set_font(r, name, size, bold)
    return p


def heading(doc, text, level=1):
    sizes = {1: 16, 2: 14, 3: 12}
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(12 if level == 1 else 8)
    pf.space_after = Pt(6 if level == 1 else 4)
    pf.line_spacing = 1.4
    pf.keep_with_next = True
    r = p.add_run(text)
    set_font(r, HEI, sizes[level], True)
    if level == 1:
        p.style = doc.styles['Heading 1']
        for r2 in p.runs:
            set_font(r2, HEI, sizes[level], True, (0, 0, 0))
    return p


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    el = OxmlElement('w:shd')
    el.set(qn('w:val'), 'clear')
    el.set(qn('w:fill'), color)
    tcPr.append(el)


def cell_text(cell, text, size=9.5, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER, name=SONG):
    cell.text = ''
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.05
    r = p.add_run(text)
    set_font(r, name, size, bold)


def table(doc, header, rows, widths=None, cap=None, align_first_left=False):
    if cap:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(cap)
        set_font(r, SONG, 10.5, True)
        p.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(header))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        cell_text(c, h, 9.2, True)
        shade(c, 'EDF2F9')
    t.rows[0].allow_break_across_pages = False
    for row in rows:
        r = t.add_row()
        r.allow_break_across_pages = False
        cells = r.cells
        for i, v in enumerate(row):
            al = WD_ALIGN_PARAGRAPH.LEFT if (align_first_left and i == 0) else WD_ALIGN_PARAGRAPH.CENTER
            cell_text(cells[i], str(v), 9.2, align=al)
    for i, row in enumerate(t.rows):
        if i < len(t.rows) - 1:
            for c in row.cells:
                for pp in c.paragraphs:
                    pp.paragraph_format.keep_with_next = True
    if widths:
        tblPr = t._tbl.tblPr
        layout = OxmlElement('w:tblLayout')
        layout.set(qn('w:type'), 'fixed')
        tblPr.append(layout)
        total = 15.2
        scale = total / sum(widths)
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w * scale)
        for col, w in zip(t.columns, widths):
            col.width = Cm(w * scale)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.0
    return t


def figure(doc, path, cap, width_cm=15.0):
    with Image.open(path) as im:
        w, h = im.size
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width_cm))
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(10)
    c.paragraph_format.line_spacing = 1.0
    c.paragraph_format.keep_together = True
    r = c.add_run(cap)
    set_font(r, SONG, 10.5, True)


def code_block(doc, lines, size=9):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.6)
    pf.space_before = Pt(2)
    pf.space_after = Pt(8)
    pf.line_spacing = 1.0
    pf.keep_together = True
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:fill'), 'F4F6F8')
    pPr.append(shd)
    for i, ln in enumerate(lines):
        r = p.add_run(ln + ('\n' if i < len(lines) - 1 else ''))
        set_font(r, MONO, size)
    return p


def add_page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('— ')
    set_font(r, SONG, 9)
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'PAGE')
    p._p.append(fld)
    r2 = p.add_run(' —')
    set_font(r2, SONG, 9)


# ---------------------------------------------------------------- 文档
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin = Cm(2.54)
sec.bottom_margin = Cm(2.54)
sec.left_margin = Cm(3.0)
sec.right_margin = Cm(2.8)
add_page_number_footer(sec)

normal = doc.styles['Normal']
normal.font.name = SONG
normal.font.size = Pt(12)
normal._element.rPr.rFonts.set(qn('w:eastAsia'), SONG)

# ---- 标题
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(10)
p.paragraph_format.space_after = Pt(4)
r = p.add_run('实验一  网络爬虫工具的使用与定制')
set_font(r, HEI, 20, True)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(10)
r = p.add_run('——基于 MFC 多线程网络蜘蛛 NetCrawler 的运行、分析与定制')
set_font(r, KAI, 12)

# ---- 个人信息
info = doc.add_table(rows=2, cols=4)
info.style = 'Table Grid'
info.alignment = WD_TABLE_ALIGNMENT.CENTER
rows = [('姓    名', '任文康', '学    号', '2024214334'),
        ('专    业', '　　　　　　　　', '班    级', '　　　　　　　　')]
for i, rw in enumerate(rows):
    for j, v in enumerate(rw):
        c = info.rows[i].cells[j]
        cell_text(c, v, 10.5, bold=(j % 2 == 0))
        if j % 2 == 0:
            shade(c, 'EDF2F9')
        c.width = Cm(2.6 if j % 2 == 0 else 5.0)
doc.add_paragraph().paragraph_format.space_after = Pt(2)

# ---- 1 实验目的与内容
heading(doc, '1  实验目的与实验内容', 1)
para(doc, '网络爬虫（Web Crawler，又称网络蜘蛛）是搜索引擎获取网页数据的第一道工序。本实验以教师提供的 '
          'MFC 多线程网络蜘蛛程序 NetCrawler 为对象，完成“读懂—跑通—改造”三个层次的训练，具体内容为：')
items = [
    '了解并掌握网络爬虫的基本原理，包括 URL 队列、多线程调度、页面抓取、链接抽取、去重与内容过滤等环节；',
    '在 VC++ 6.0 平台上编译、运行给定程序，完成一次真实的站点抓取，并对抓取性能做定量分析；',
    '阅读源码，剖析工程中最主要的类与函数，弄清其数据流与线程协作方式；',
    '对程序的部分功能进行修改与定制（网页大小限制、只抓图片、链接提取方式改进），并验证修改效果。',
]
for i, it in enumerate(items, 1):
    para(doc, '（%d）%s' % (i, it))

# ---- 2 实验环境
heading(doc, '2  实验环境与准备工作', 1)
para(doc, '实验在 Windows 11（x64）下进行，客户端为 32 位控制台/图形混合的 MFC 程序，HTTP 通信全部由 WinINet '
          '完成，因此无需安装额外的网络库。程序自带的 Release 版本可直接运行，工程文件为 NetCrawler.dsw，'
          '用 VC++ 6.0 打开即可编译。主要工程文件与职责见表 1。')
table(doc,
      ['文件', '作用'],
      [('NetCrawler.cpp/.h', '应用程序类 CNetCrawlerApp，负责装载主对话框'),
       ('NetCrawlerDlg.cpp/.h', '主界面：新建工程、暂停/继续、停止、状态日志与进度条'),
       ('ProjectDlg.cpp/.h', '“新建工程”参数对话框：起始 URL、线程数、本地目录、URL 过滤串'),
       ('MainThread.cpp/.h', '工程主控线程 + 全局函数 FindURL()、DownloadFile()，是抓取的核心'),
       ('DownloadData.cpp/.h', '多线程共享数据区：URL 队列、临界区、活动线程计数'),
       ('NetCrawler.rc', '对话框与控件资源定义（控件 ID 见 Resource.h）')],
      widths=[5.2, 10.0], cap='表 1  工程主要文件及职责', align_first_left=True)
para(doc, '准备工作包括：阅读讲义中关于 HTTP 协议、URL 绝对化、临界区保护的章节；熟悉 VC++ 6.0 的 ClassView 与 '
          '资源编辑器；把教师提供的 Crawler 目录整体拷贝到本地，确认 Release\\NetCrawler.exe 可以启动，'
          '界面出现“Welcome to NetCrawler!”即表示运行环境正常。')

# ---- 3 原理与流程
heading(doc, '3  网络蜘蛛的原理与流程', 1)
heading(doc, '3.1  基本原理', 2)
para(doc, '一个蜘蛛要“自己找路”，必须维护一个待抓 URL 集合（通常用队列实现），并按下面的闭环反复执行：')
principle = [
    ('种子注入', '把用户给定的起始 URL 放入 URL 队列，作为唯一的入口。'),
    ('取任务', '工作线程加锁后从队头取出一个 URL，同时把活动线程计数加一。'),
    ('抓取页面', '按 HTTP 协议发起 GET 请求；遇到 301/302 需要解析 Location 后重试。'),
    ('内容处理', '把响应写盘：抽取正文（去标签）或保存二进制资源。'),
    ('链接抽取', '从原始页面里找出所有候选链接，做绝对化、协议过滤、域名过滤、去重。'),
    ('回填队列', '把新链接压入队尾；线程结束后计数减一，队列不空则继续派发。'),
]
for i, (k, v) in enumerate(principle, 1):
    para(doc, '第 %d 步，%s：%s' % (i, k, v))
para(doc, '其中“去重”和“域名约束”是蜘蛛不至于跑飞的关键：前者靠一趟线性查表（本程序是 4000 项数组），'
          '后者靠用户填写的“URL 中要包含以下内容”字符串。')

heading(doc, '3.2  本程序的抓取流程', 2)
para(doc, '结合源码，NetCrawler 的一次完整抓取可归纳为图 1 所示的十步。用户点“新建工程”后，'
          'MainThread 线程弹出参数对话框，把参数写入共享数据区 DownloadData，然后进入 Run() 的主循环：'
          '只要“队列非空或仍有活动线程”就继续休眠 100 ms 并尝试派发新线程，直到队列耗尽。')
figure(doc, os.path.join(FIG, 'flow.png'), '图 1  NetCrawler 的抓取主流程', 14.0)

# ---- 4 原理分析
heading(doc, '4  抓取工具的原理分析', 1)
para(doc, '整个工程可以看成“一个界面 + 一个主控线程 + N 个工作线程 + 一个共享数据区”，四者的分工见表 2。'
          '本章分析针对教师提供的原始代码（改动前的副本备份为 MainThread.cpp.bak），第 6 章的定制即在它的基础上进行。')
table(doc,
      ['类 / 函数', '角色', '关键实现'],
      [('CNetCrawlerDlg', '界面与状态显示', 'CCriticalSection 保护日志控件；定时器刷新进度；Add() 滚动输出抓取状态'),
       ('CProjectDlg', '参数采集', 'DDX/DDV 把编辑框内容映射为起始 URL、线程数（1~200）、目录、过滤串'),
       ('MainThread::Run', '主控调度', '循环等待，AddThread() 成功则 AfxBeginThread(DownloadFile)'),
       ('DownloadFile', '工作线程主体', 'CHttpConnection 发 GET；处理 301；写盘；调用 FindURL'),
       ('DownloadData', '共享数据区', 'CCriticalSection + 4000 项 CString 数组模拟队列，另有活动线程计数'),
       ('FindURL', '链接抽取', '逐行找 href，解析引号/裸串，绝对化后按域名过滤并入队'),
       ('TrimString', '正文抽取', '状态机方式剥离 <> 标签与 {} 注释，可选丢弃非中文行')],
      widths=[3.9, 3.0, 8.3], cap='表 2  主要类与函数的职责', align_first_left=True)

heading(doc, '4.1  DownloadData：多线程共享数据区', 2)
para(doc, 'DownloadData 是所有线程唯一的交汇点，因此它的每个成员函数都必须先 criSection.Lock()、'
          '最后 Unlock()。取任务与压任务分别对应队头读、队尾写：')
code_block(doc, [
    'bool DownloadData::GetCurURL(CString &str)',
    '{',
    '    criSection.Lock();',
    '    if(uCur_URLptr>=uCur_URLnum){ criSection.Unlock(); return FALSE; }',
    '    str=URLcontainer[uCur_URLptr];',
    '    uCur_URLptr++;                      // 队头指针后移，相当于出队',
    '    criSection.Unlock();',
    '    return TRUE;',
    '}',
    'bool DownloadData::AddURL(CString &str)',
    '{',
    '    criSection.Lock();',
    '    if(uCur_URLnum==uMaxSizeOfContainer){ criSection.Unlock(); return FALSE; }',
    '    URLcontainer[uCur_URLnum]=str;      // 写入队尾',
    '    uCur_URLnum++;',
    '    criSection.Unlock();',
    '    return FALSE;',
    '}',
])
para(doc, '这种“数组 + 两个游标”的实现省去了链表开销，但只能出队不能复用空间，队列上限被写死为 4000；'
          '一旦 4000 个位置用完，FindURL 中的 IsFull() 判断会直接中断链接抽取，这也是大站点抓取规模的天花板。')

heading(doc, '4.2  DownloadFile：一次完整请求的细节', 2)
para(doc, 'DownloadFile 是工作线程的入口，它的处理顺序很有代表性：')
para(doc, '（1）先用 AfxParseURL 判断协议类型，非 HTTP 直接抛异常；随后 GetHttpConnection 建立连接，'
          'OpenRequest 以 GET 方式请求，并附加 Accept: text/* 与 User-Agent 头。')
para(doc, '（2）取回状态码。若是 301/302/303，则从原始响应头里截出 Location，重新解析后在新地址上重试一次；'
          '若仍非 200，抛 CInternetException，进入 catch 分支统一释放连接、打印“Download failed!”。')
para(doc, '（3）抓取成功后，正文按行 ReadString 读入，用 CStdioFile 以文本方式写入本地 1.txt、2.txt……；'
          '同时把原始页面写入 xxx.tmp，供 FindURL 抽取链接，抽取完立即删除临时文件。')
para(doc, '（4）状态通过 pDlg->Add() 回写到界面，进度条 StepIt() 前进一步，最后 DeleThread() 把活动线程计数减一。')
para(doc, '值得注意的一点是线程模型：DownloadFile 是一个全局函数而非类的成员，它靠传入的 MainThread* 指针取得'
          '共享数据区；同时它引用了两个全局量 pDlg 与 ThreadPause，属于典型的“全局变量 + 线程”写法。')

heading(doc, '4.3  FindURL：链接抽取的实现与局限', 2)
para(doc, 'FindURL 逐个读取临时文件的行，用 CString::Find("href") 定位标记，然后按引号、单引号、裸串三种写法'
          '分支取串，再做绝对化（InternetCombineUrl）、mailto/# 过滤、后缀过滤、域名过滤与去重。核心片段如下：')
figure(doc, os.path.join(FIG, 'code_findurl.png'), '图 2  FindURL() 中每行只解析第一个 href 的片段（原始版本）', 12.6)
para(doc, '关键问题在 i=str_Line.Find(mark) 这一句：每读一行只找一次 href，取完就把整行裁掉进入下一行。'
          '对于早期“一个 <a> 占一行”的静态网页没有问题；但一旦页面被压缩成少量超长行（现代前端构建的产物），'
          '一行里可能有上百个链接，程序也只会取走第一个，其余全部丢失。第 6 章会针对这点给出改进代码，'
          '并用实测数据说明差距。')

heading(doc, '4.4  TrimString：正文抽取', 2)
para(doc, 'TrimString 用一个简单状态机完成“去标签”：变量 w 记录当前是否处在 <> 内部，变量 k 记录 { } 注释嵌套层数，'
          '只有在 w==0 且 k==0 时才把字符复制到目标缓冲区，并把标签之间的空白压成一个空格。'
          '当“汉语”复选框被勾选而该行又没有中文字符时，整行会被丢弃，从而达到“只留中文正文”的目的。')

# ---- 5 实验设计与结果
heading(doc, '5  实验设计与结果', 1)
heading(doc, '5.1  实验设计', 2)
para(doc, '为了让数据既有规模又不至于失控，实验选取湖北大学主页（http://www.hubu.edu.cn/）作为抓取对象：'
          '该站首页 HTML 为 77 906 字节，按第 4.3 节的算法可提取出 111 个同域链接，属于“链接结构规整、'
          '页面体积偏小”的典型教育站点，适合做定量对比。抓取参数在“新建工程”对话框中设置，'
          '除线程数目外其余各项三组保持一致，如图 3 所示。')
figure(doc, os.path.join(LAB, 'shot_hubu_t5_01_project.png'), '图 3  “新建工程”参数设置（以 5 线程组为例）', 11.6)
para(doc, '三组实验只改变“线程数目”这一个变量，其余参数完全相同：起始 URL 相同、本地目录各自独立、'
          '保存文件起始 id 为 1、“URL 中要包含以下内容”填 hubu.edu.cn、勾选“汉语”、每组固定抓取 45 s 后'
          '点击“停止”。抓取过程中每 2 s 统计一次输出目录的文件数与总字节数，结束后读取状态框统计成功/失败次数。'
          '运行时的状态滚动输出如图 4，每一行 URL 下面是该页的抓取结果。')
table(doc,
      ['实验组', '线程数', '抓取时长', '成功页数', '失败次数', '总字节数', '平均页大小'],
      [('A', '1', '46.64 s', '240', '37', '2 094 950 B（2.00 MB）', '8.5 KB'),
       ('B', '5', '46.62 s', '360', '74', '2 777 993 B（2.65 MB）', '7.5 KB'),
       ('C', '10', '46.68 s', '362', '74', '2 783 724 B（2.65 MB）', '7.5 KB')],
      widths=[1.5, 2.2, 2.0, 2.0, 2.0, 4.4, 2.2], cap='表 3  三组抓取实验的总体结果')
figure(doc, os.path.join(LAB, 'shot_hubu_t1_03_running.png'), '图 4  抓取过程中的状态滚动输出（1 线程组）', 13.2)

heading(doc, '5.2  抓取速度分析', 2)
para(doc, '由表 3 可换算出三组实验的吞吐量，结果见表 4。这里的“页/秒”按“输出文件数 ÷ 抓取时长”计算，'
          '每一页对应一个 .txt 文件，口径与程序自身的计数一致。')
table(doc,
      ['实验组', '线程数', '页/秒', '页/分', '数据速率', '成功率'],
      [('A', '1', '5.15', '309', '43.9 KB/s', '86.6%（240/277）'),
       ('B', '5', '7.72', '463', '58.2 KB/s', '82.9%（360/434）'),
       ('C', '10', '7.75', '465', '58.3 KB/s', '83.0%（362/436）')],
      widths=[1.6, 1.8, 2.0, 2.0, 3.0, 4.2], cap='表 4  三组实验的吞吐量与成功率')
para(doc, '可以读出两个结论：其一，单线程时受“一次只能有一个请求在途”的限制，速度只有 5.15 页/秒；'
          '增加到 5 线程后提升 50%，说明瓶颈主要在等待网络往返而不是本机处理。其二，从 5 线程增加到 10 线程，'
          '吞吐几乎不再变化（7.72 → 7.75 页/秒），原因是同一个站点对小爬虫的并发连接数有限制，'
          '再加上本机到校园网的带宽与站点本身的响应能力已经饱和——线程数超过了“有效并发”，'
          '多出来的线程只是在排队，反而让失败次数与 5 线程组持平、成功率略降。')
para(doc, '另外，平均页大小随线程数增加而下降（8.5 KB → 7.5 KB），原因是并发后抓到的更多是体积很小的列表页与'
          '跳转页：5 线程组中 31% 的页面不足 4 KB，而 1 线程组只有 24%。这也提示：单看“页数”容易被小页面“注水”，'
          '评估爬虫效率时应同时看页数与字节数。')

heading(doc, '5.3  网页大小分布', 2)
para(doc, '对 B 组 360 个输出文件按体积分桶统计，结果见表 5 与图 5。')
table(doc,
      ['体积区间', '页数', '占比', '典型内容'],
      [('< 4 KB', '112', '31.1%', '栏目跳转页、空模板页、纯图片列表页'),
       ('4 KB ~ 16 KB', '235', '65.3%', '新闻列表页、通知公告页（正文较短）'),
       ('16 KB ~ 64 KB', '13', '3.6%', '首页、机构设置等综合性长页面'),
       ('≥ 64 KB', '0', '0', '—')],
      widths=[3.4, 2.2, 2.2, 7.4], cap='表 5  B 组网页体积分布（共 360 页）')
para(doc, '该组页面中位数为 7 232 B、最大 55 595 B、最小 65 B，平均 7.5 KB。最小的一批只有几十到一百多字节，'
          '打开后发现只有“URL + 标题”两行——这类页面或者标题为空，或者是 302 跳转后的空壳页，'
          '说明程序对“没有正文的页面”缺少过滤，会在输出目录里留下大量无效文件。')
figure(doc, os.path.join(FIG, 'size_dist.png'), '图 5  B 组网页体积分布', 12.4)

heading(doc, '5.4  抓不下来的网页及原因', 2)
para(doc, 'B 组共记录 74 次 Download failed!，把它们逐条取出后按协议统计，发现 73 条是 https:// 开头的链接，'
          '只有 1 条是 http。典型样本见表 6。')
table(doc,
      ['失败 URL（节选）', '失败原因初判', '用 curl 复核'],
      [('https://news.hubu.edu.cn/info/1051/54450.htm', 'HTTPS 链接', '200，21 335 B'),
       ('https://mail.hubu.edu.cn/', 'HTTPS 链接', '200，67 664 B'),
       ('https://eng.hubu.edu.cn/', 'HTTPS 链接', '200，58 202 B')],
      widths=[8.9, 3.4, 2.9], cap='表 6  失败链接抽样与复核', align_first_left=True)
para(doc, '用 curl 携带同样的 User-Agent 访问这三个地址，均返回 200 且内容完整，说明站点本身没有问题，'
          '失败出在程序这一侧：DownloadFile 只按“主机名 + 端口号”建立 CHttpConnection，并没有带上 '
          'INTERNET_FLAG_SECURE 之类的加密标志，队列里直接出现的 https 链接会被当成明文请求发往 443 端口，'
          '服务器握手失败后断开连接。')
para(doc, '与之对照的是程序对 301 跳转的处理：当起始地址 http://xiaolinnote.com/ai/ 被服务器 301 到 '
          'https://www.xiaolinnote.com/ai/ 时，WinINet 接管了这次跳转的加密协商，页面仍能正常取回（实测抓到了 '
          '22 650 B 的完整正文）。也就是说，本程序“顺着跳转走”能进 HTTPS，但“直接抓 HTTPS”不行，'
          '这解释了为什么同一站点里有的页面抓得到、有的抓不到。')
para(doc, '除协议问题外，本次实验还观察到两类“抓不到”的现象：一是正文为空的页面（65 B 的空壳文件），'
          '属于页面本身没有内容，程序仍会当作成功；二是链接抽取的漏抓，详见第 6.3 节。')

heading(doc, '5.5  小结', 2)
para(doc, '综合以上数据：在 5 线程、45 s 的条件下，本程序对中小型静态站点可稳定达到约 460 页/分、58 KB/s，'
          '成功率约 83%；继续增加线程收益很小；受限最大的是 HTTPS 支持与链接抽取方式。这些结论直接指向'
          '第 6 章的三个定制点。')

# ---- 6 定制
heading(doc, '6  网络蜘蛛的定制', 1)
para(doc, '定制部分共做三处改动，均直接修改 MainThread.cpp（原文件已备份为 MainThread.cpp.bak）。'
          '为了方便切换，前两项用两个宏控制：MAX_PAGE_SIZE 控制网页大小上限，IMAGE_ONLY 控制“只抓图片”。')
code_block(doc, [
    '// 【定制一】网页大小限制：超过 MAX_PAGE_SIZE 字节的网页直接丢弃',
    '#define MAX_PAGE_SIZE   (8*1024)',
    '// 【定制二】只抓取图片：1 表示只抓图片，0 表示仍抓网页正文',
    '#define IMAGE_ONLY      1',
])

heading(doc, '6.1  定制一：限定只抓一定大小的网页', 2)
para(doc, '原程序对页面体积完全不设限，遇到几百 KB 的长页面或误入大文件时会拖慢整体进度，也容易把磁盘写满。'
          '修改思路是“两次判断”：请求成功后先读 Content-Length，超限的直接放弃；若服务器未给出长度（分块传输），'
          '则在读正文时另行累计实读字节数（与 Content-Length 分开计量，避免重复计数），一旦越界立即中断'
          '并删除已写文件。前者见图 6，后者见下面的兜底片段。')
figure(doc, os.path.join(FIG, 'code_size.png'), '图 6  按 Content-Length 丢弃超大网页', 13.6)
code_block(doc, [
    '// 读取正文时累计实读字节数，作为没有 Content-Length 时的兜底',
    'dwReadLen += s.GetLength() + 2;',
    'if(dwReadLen > MAX_PAGE_SIZE) break;',
    '...',
    'if(dwContentLen > MAX_PAGE_SIZE || dwReadLen > MAX_PAGE_SIZE)  // 超限则删文件',
    '{',
    '    DeleteFile(str_FileName);',
    '    if(b)DeleteFile(str_FileName+_T(".tmp"));',
    '    ...',
    '    pDlg->Add(URL+"\\r\\nSkipped: larger than MAX_PAGE_SIZE!\\r\\n",0);',
    '    return 0;',
    '}',
])
para(doc, '为了给出定量的效果，把同一条规则作用在 B 组的 360 个真实抓取结果上（按输出文件体积判断），'
          '不同上限下的保留情况见表 7。')
table(doc,
      ['MAX_PAGE_SIZE', '保留页数', '丢弃页数', '丢弃比例', '说明'],
      [('8 KB', '190', '170', '47.2%', '本次实验采用，可显著压缩存储'),
       ('16 KB', '347', '13', '3.6%', '几乎不损失内容，适合一般抓取'),
       ('32 KB', '357', '3', '0.8%', '只拦截个别超长页面')],
      widths=[3.2, 2.2, 2.2, 2.2, 5.0], cap='表 7  不同大小上限对 B 组结果的影响')
para(doc, '可以看到：上限设成 8 KB 会丢掉近一半页面（多为 4~8 KB 的列表页），适合只做“快照式”采集；'
          '设成 16 KB 只丢 13 页且都是长页面，是“保内容”和“控体积”之间比较平衡的取值。实际使用时'
          '建议按目标站点的中位页大小来定，而不是拍一个绝对值。')

heading(doc, '6.2  定制二：限定只抓取图片', 2)
para(doc, '“只抓图片”需要同时改三处，缺一不可：链接过滤把后缀判断从 .htm/.html 换成图片后缀；保存环节不再抽取正文，'
          '而是按二进制原样落盘；请求头把 Accept 由 text/* 改成 image/*。前两处的代码见图 8 与图 9。')
figure(doc, os.path.join(FIG, 'code_imgfilter.png'), '图 8  链接后缀过滤：只接受图片', 12.6)
figure(doc, os.path.join(FIG, 'code_image.png'), '图 9  图片按二进制保存，跳过正文抽取', 15.2)
para(doc, '第三处只改请求头一行，用宏区分两种模式：')
code_block(doc, [
    '#if IMAGE_ONLY',
    '    pHttpFile->AddRequestHeaders(_T("Accept: image/*\\r\\nUser-Agent: MFC\\r\\n"));',
    '#else',
    '    pHttpFile->AddRequestHeaders(_T("Accept: text/*\\r\\nUser-Agent: MFC\\r\\n"));',
    '#endif',
])
para(doc, '这里的关键是把 CStdioFile 的文本模式换成 CFile::typeBinary。图片是二进制数据，若沿用文本方式写入，'
          '遇到 0x0D、0x1A 等字节会被当成换行或文件结束符处理，落盘后图片必然损坏；改为 4096 字节分块 Read/Write '
          '才能保证字节流完整。')
para(doc, '为了说明图片抓取的量级，对首页的 <img> 标签做了一次统计：页面共出现 48 个 <img>，去重后 31 个不同的 src；'
          '抽样下载其中 10 个，体积从 513 B 的图标到 3 502 902 B 的宣传图不等，平均 1 290.6 KB。'
          '与正文平均 7.5 KB 相比，图片平均体积是网页的 170 倍，因此“只抓图片”时绝不能再沿用 8 KB 的上限，'
          '否则连 logo（12 757 B）都会被丢掉——这也是把两个宏分开定义的原因，图片模式建议把上限放宽到 512 KB 以上。')

heading(doc, '6.3  定制三（拓展）：一行内解析全部 href', 2)
para(doc, '第 4.3 节指出 FindURL 每行只取一个 href。改动办法是把“解析单个 href”的分支抽成独立函数 ParseOneHref()，'
          '然后在行内用游标循环调用，直到找不到为止，如图 10（节选，定制二的后缀过滤分支已略去）。')
figure(doc, os.path.join(FIG, 'code_loop.png'), '图 10  一行内循环解析全部 href', 14.6)
para(doc, '为验证改动价值，按原算法与改进算法分别对同一份页面做链接提取（脚本严格复刻源码的每个分支，'
          '并用原程序的真实运行结果校准：对 https://xiaolinnote.com/ai/ 这一页，复刻算法输出的链接与程序日志'
          '完全一致，都是 1 条），结果见表 8。')
table(doc,
      ['页面', 'HTML 体积', '含 href 的行数', '原算法提取', '改进算法提取'],
      [('http://xiaolinnote.com/ai/', '59 725 B', '5 行（其中两行分别含 198、159 个）', '1', '332')],
      widths=[4.6, 2.4, 4.6, 1.8, 1.8], cap='表 8  同一页面两种抽取算法的对比', align_first_left=True)
para(doc, '差距达两个数量级：对采用现代前端构建（HTML 被压缩成少量超长行）的站点，原程序几乎“抓不动”，'
          '抓取会在一两页之后就因队列耗尽而结束；改进后同一页可展开 332 个候选链接，蜘蛛才真正“走”起来。'
          '这也解释了最初用技术博客站点试抓时只得到 2 个文件的现象。')

heading(doc, '6.4  定制后的整体效果', 2)
para(doc, '把三项定制放在一起看：定制一控制单页体积、定制二改变抓取资源类型、定制三扩大可发现链接的规模，'
          '三者作用在不同的环节（下载前、保存时、抽取时），互不冲突。为避免互相干扰，工程里用宏开关控制：'
          'IMAGE_ONLY=0 时编译出“正文版”，=1 时编译出“图片版”，MAX_PAGE_SIZE 则按用途分别取值。')
para(doc, '图 11 是“URL 中要包含以下内容”填 hubu.edu.cn/yhtd 后的运行结果：蜘蛛只在院系设置这一个栏目内展开，'
          '18.6 s 内抓到 6 个页面后队列耗尽，程序弹出“任务完成!”，成功率 100%。这说明利用程序自带的'
          '过滤串就能完成最轻量的一类定制——限定抓取范围，无需改一行代码。')
figure(doc, os.path.join(LAB, 'shot_hubu_scope_03_running.png'), '图 11  用 URL 过滤串限定抓取范围（仅 /yhtd/ 栏目）', 14.6)

# ---- 7 总结
heading(doc, '7  实验总结', 1)
para(doc, '本次实验把一个小型 MFC 蜘蛛从“能跑”读到了“知道它为什么这样跑”。在性能上，5 线程 45 s 抓取 360 页、'
          '2.65 MB，约 460 页/分，线程数继续增加收益消失，瓶颈在站点并发限制与单请求往返时间；'
          '在能力上，暴露出的两个短板很典型：一是只走“主机 + 端口”的明文连接，队列里的 https 链接全部失败（占失败总数的 98.6%）；'
          '二是按行抽取链接，遇到压缩 HTML 就漏抓。')
para(doc, '定制部分的三处改动分别对应体积、类型与规模：限定大小让存储可控（8 KB 上限可减少 47.2% 的文件），'
          '只抓图片需要同时改请求头、后缀过滤和二进制写盘，行内多链接则把单页可发现的链接从 1 个提高到 332 个。'
          '这些改动都不大，但都必须建立在读懂 DownloadData 的临界区保护、DownloadFile 的异常处理路径，'
          '以及 FindURL 的字符串分支之上——这正是本实验“读源码”部分的价值所在。')
para(doc, '进一步可以做的改进还有：把 URL 队列换成 STL 的 deque 或哈希表去重，消除 4000 条的上限与 O(n) 查重；'
          '为 WinINet 会话加上 INTERNET_FLAG_SECURE 与自定义 UA、Referer；增加 robots.txt 解析与按域名限速，'
          '让蜘蛛在“抓得动”之外还“抓得礼貌”。')

doc.save(OUT)
print('saved', OUT, os.path.getsize(OUT))
