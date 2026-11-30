# -*- coding: utf-8 -*-
"""docx 排版后处理：图片与题注同页、目录样式收紧。

用法：python tools/docx_polish.py <docx>
"""
import sys

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt

TOC_SPEC = {
    "toc1": (9.5, 11.2, 2.0, 0.0),
    "toc2": (9.0, 10.3, 0.0, 0.0),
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
    return touched_styles, img_count, no_split, appendix_breaks, keep_next


if __name__ == "__main__":
    styles, imgs, rows, apx, kn = polish(sys.argv[1])
    print(f"toc styles: {styles} | images locked: {imgs} | rows cantSplit: {rows} | appendix breaks: {apx} | keepNext: {kn}")
