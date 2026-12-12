# -*- coding: utf-8 -*-
"""docx 排版后处理：图片与题注同页、目录样式收紧。

用法：python tools/docx_polish.py <docx>
"""
import sys

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt

TOC_SPEC = {
    "toc1": (9.5, 10.6, 1.2, 0.0),
    "toc2": (8.9, 9.2, 0.0, 0.0),
}


def has_drawing(paragraph):
    el = paragraph._p
    return bool(el.findall(".//" + qn("w:drawing"))) or bool(el.findall(".//" + qn("w:pict")))


def polish(path):
    doc = Document(path)

    # 1) 目录样式收紧
    touched_styles = []
    for style in doc.styles:
        key = style.name.lower().replace(" ", "")
        if key in TOC_SPEC:
            size, line, before, after = TOC_SPEC[key]
            pf = style.paragraph_format
            pf.line_spacing = Pt(line)
            pf.space_before = Pt(before)
            pf.space_after = Pt(after)
            style.font.size = Pt(size)
            touched_styles.append(style.name)

    # 1b) 目录末尾的空白段与分节符段落压成极小高度。
    # 目录恰好填满一页时，分节符所在段落会被挤到下一页，产生一整页空白。
    tiny = 0
    for p in doc.paragraphs:
        if p.text.strip():
            continue
        name = (p.style.name if p.style is not None else "").lower()
        pPr = p._p.pPr
        is_sect = pPr is not None and pPr.find(qn("w:sectPr")) is not None
        if name.startswith("toc") or is_sect:
            pf = p.paragraph_format
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            pf.line_spacing = Pt(1)
            tiny += 1

    # 2) 图片段落与后续题注保持同页
    img_count = 0
    for p in doc.paragraphs:
        if has_drawing(p):
            p.paragraph_format.keep_with_next = True
            img_count += 1

    # 3) 表格行内禁止断页（表头重复由转换器写入）
    no_split = 0
    for table in doc.tables:
        for row in table.rows:
            trPr = row._tr.get_or_add_trPr()
            if trPr.find(qn("w:cantSplit")) is None:
                el = trPr.makeelement(qn("w:cantSplit"), {})
                trPr.append(el)
                no_split += 1

    # 4) 段落紧跟表格时，保持与表格同页（题注、代码块引言等）
    keep_next = 0
    body = doc.element.body
    kids = list(body)
    for idx, el in enumerate(kids[:-1]):
        if el.tag != qn("w:p") or kids[idx + 1].tag != qn("w:tbl"):
            continue
        pPr = el.find(qn("w:pPr"))
        if pPr is None:
            pPr = el.makeelement(qn("w:pPr"), {})
            el.insert(0, pPr)
        if pPr.find(qn("w:keepNext")) is None:
            pPr.append(pPr.makeelement(qn("w:keepNext"), {}))
            keep_next += 1

    # 5) 附录一级标题另起一页（避免标题与首个代码块被拆开、留下大片空白）
    appendix_breaks = 0
    for p in doc.paragraphs:
        st = p.style.name if p.style is not None else ""
        if st.lower().startswith("heading 1") and p.text.strip().startswith("附录"):
            p.paragraph_format.page_break_before = True
            appendix_breaks += 1

    doc.save(path)
    return touched_styles, img_count, no_split, appendix_breaks, keep_next, tiny


def squash_toc_tail(path):
    """把目录末尾的空段（更新目录后由 Word 生成）压成 1pt，避免挤出空白页。

    须在 Word 更新过目录之后再执行：目录字段生成前该段落并不存在。
    """
    doc = Document(path)
    ps = doc.paragraphs
    idx = [i for i, p in enumerate(ps) if p.style and p.style.name.lower().startswith("toc")]
    if not idx:
        print("no toc")
        return 0
    n = 0
    for p in ps[idx[-1] + 1: idx[-1] + 4]:
        if p.text.strip():
            break
        pf = p.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = Pt(1)
        n += 1
    doc.save(path)
    print(f"tail squashed: {n}")
    return n


if __name__ == "__main__":
    if "--tail" in sys.argv:
        squash_toc_tail(sys.argv[1])
    else:
        styles, imgs, rows, apx, kn, tiny = polish(sys.argv[1])
        print(f"toc styles: {styles} | tiny: {tiny} | images locked: {imgs} | rows cantSplit: {rows} | appendix breaks: {apx} | keepNext: {kn}")
