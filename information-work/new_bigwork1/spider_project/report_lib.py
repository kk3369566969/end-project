# -*- coding: utf-8 -*-
"""report_lib.py - Word 报告排版工具库（A4、中文论文式版式）"""
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

SONG = "宋体"
HEI = "黑体"
MONO = "Consolas"
EN = "Times New Roman"

CONTENT_W = 15.5  # 正文可用宽度（cm）


def _set_font(run, cn=SONG, en=EN, size=12, bold=False, color=None):
    run.font.name = en
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), cn)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)


def new_document():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin, sec.bottom_margin = Cm(2.54), Cm(2.54)
    sec.left_margin, sec.right_margin = Cm(3.0), Cm(2.5)
    sec.header_distance, sec.footer_distance = Cm(1.5), Cm(1.75)

    st = doc.styles["Normal"]
    st.font.size = Pt(12)
    st.font.name = EN
    st.element.rPr.rFonts.set(qn("w:eastAsia"), SONG)
    pf = st.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = Pt(24)

    specs = [("Heading 1", 16, 18, 12), ("Heading 2", 14, 12, 6),
             ("Heading 3", 12, 6, 4)]
    for name, size, before, after in specs:
        s = doc.styles[name]
        s.font.name = EN
        s.font.size = Pt(size)
        s.font.bold = True
        s.font.color.rgb = RGBColor(0, 0, 0)
        s.element.rPr.rFonts.set(qn("w:eastAsia"), HEI)
        p = s.paragraph_format
        p.first_line_indent = Pt(0)
        p.space_before = Pt(before)
        p.space_after = Pt(after)
        p.line_spacing = 1.3
        p.keep_with_next = True
    doc.styles["Heading 1"].paragraph_format.page_break_before = True
    return doc


def H1(doc, text):
    return doc.add_heading(text, level=1)


def H2(doc, text):
    return doc.add_heading(text, level=2)


def H3(doc, text):
    return doc.add_heading(text, level=3)


def P(doc, text, indent=True, size=12, bold=False, align="just", after=0,
      before=0, color=None, cn=SONG):
    p = doc.add_paragraph()
    p.alignment = {"just": WD_ALIGN_PARAGRAPH.JUSTIFY,
                   "left": WD_ALIGN_PARAGRAPH.LEFT,
                   "center": WD_ALIGN_PARAGRAPH.CENTER}[align]
    p.paragraph_format.first_line_indent = Pt(size * 2) if indent else Pt(0)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.space_before = Pt(before)
    r = p.add_run(text)
    _set_font(r, cn=cn, size=size, bold=bold, color=color)
    return p


def BULLET(doc, text, size=12, level=0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Pt(24 + level * 18)
    p.paragraph_format.first_line_indent = Pt(-0)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(text)
    _set_font(r, size=size)
    return p


def CAPTION(doc, text, before=4, after=10):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    _set_font(r, cn=SONG, size=10.5, bold=True)
    return p


def IMG(doc, path, caption, width=CONTENT_W, before=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width))
    CAPTION(doc, caption)


def _shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def _cell_text(cell, text, size=10, bold=False, align="center"):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = {"center": WD_ALIGN_PARAGRAPH.CENTER,
                   "left": WD_ALIGN_PARAGRAPH.LEFT}[align]
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(str(text))
    _set_font(r, cn=SONG, size=size, bold=bold)


def TBL(doc, caption, headers, rows, widths, size=9.5, align=None,
        header_fill="E8EEF7", zebra=True):
    if caption:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.keep_with_next = True
        r = p.add_run(caption)
        _set_font(r, size=9.5, bold=True)

    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    t._tbl.tblPr.append(lay)
    for i, w in enumerate(widths):
        t.columns[i].width = Cm(w)

    # 表头跨页重复 + 行内不分页
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)
    for row in t.rows:
        pr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        cs.set(qn("w:val"), "true")
        pr.append(cs)

    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.width = Cm(widths[i])
        _cell_text(c, h, size=size, bold=True)
        _shade(c, header_fill)
    for ri, row in enumerate(rows, 1):
        for ci, val in enumerate(row):
            c = t.rows[ri].cells[ci]
            c.width = Cm(widths[ci])
            a = "center" if (align is None or align[ci] == "c") else "left"
            _cell_text(c, val, size=size, align=a)
            if zebra and ri % 2 == 0:
                _shade(c, "F5F7FA")

    # 小表整体不跨页；大表至少保证表头与首行不落单（表头跨页重复）
    keep_rows = t.rows[:-1] if len(rows) <= 8 else t.rows[:2]
    for row in keep_rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next = True

    # 表后留白
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(6)
    sp.paragraph_format.line_spacing = 1.0
    return t

def add_page_field(paragraph, prefix="", suffix=""):
    if prefix:
        r0 = paragraph.add_run(prefix)
        _set_font(r0, size=9, color=RGBColor(0x60, 0x60, 0x60))
    run = paragraph.add_run()
    _set_font(run, size=9, color=RGBColor(0x60, 0x60, 0x60))
    f1 = OxmlElement("w:fldChar")
    f1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    f2 = OxmlElement("w:fldChar")
    f2.set(qn("w:fldCharType"), "end")
    run._r.append(f1)
    run._r.append(instr)
    run._r.append(f2)


def setup_footer(section, header_text=""):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    add_page_field(p, prefix="— ", suffix=" —")
    if header_text:
        hp = section.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hp.paragraph_format.first_line_indent = Pt(0)
        r = hp.add_run(header_text)
        _set_font(r, size=9, color=RGBColor(0x70, 0x70, 0x70))


def restart_numbering(section, start=1):
    sectPr = section._sectPr
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:start"), str(start))
    sectPr.append(pg)


def add_toc(doc, levels='1-2'):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(0)
    run = p.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), f'TOC \\o "{levels}" \\h \\z \\u')
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "（目录为自动生成域：在 Word 中按 Ctrl+A 后按 F9，或右键“更新域”即可刷新页码）"
    r.append(t)
    fld.append(r)
    p._p.append(fld)
