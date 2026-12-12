# -*- coding: utf-8 -*-
"""压缩目录（TOC）行距与字号，避免目录末尾两三行溢出到单独一页。

editor_sdk 生成的目录使用 Word 内置 `toc 1/2/3` 样式，默认行距较松；
章节标题较多时（如第 8 章 25 个标题），目录会多出 2~3 行形成一页几乎空白的页。
本脚本把 toc 样式的行距设为单倍、段前后间距设为 0、字号 10.5pt。

用法：python tools/tighten_toc.py <docx> [<docx> ...]
"""
import sys

from docx import Document
from docx.shared import Pt


def squeeze_references(doc):
    """参考文献条目行距 1.5 太松，最后一条常被挤到下一页只剩一行。
    把「参考文献」之后的段落改为 1.25 倍行距、2pt 段后距，通常可回收 3~5 行。"""
    paras = doc.paragraphs
    start = None
    for i, p in enumerate(paras):
        if p.text.strip() == "参考文献":
            start = i
    if start is None:
        return 0
    count = 0
    for p in paras[start + 1:]:
        if not p.text.strip():
            continue
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_after = Pt(3)
        count += 1
    return count


def tighten(path):
    doc = Document(path)
    styled = 0
    for style in doc.styles:
        name = (style.name or "").lower()
        if not name.startswith("toc"):
            continue
        pf = style.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.0
        try:
            style.font.size = Pt(10.5)
        except (AttributeError, ValueError):
            pass
        styled += 1

    direct = 0
    for para in doc.paragraphs:
        name = (para.style.name or "").lower() if para.style is not None else ""
        if not name.startswith("toc"):
            continue
        pf = para.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.0
        for run in para.runs:
            run.font.size = Pt(10.5)
        direct += 1

    refs = squeeze_references(doc)
    doc.save(path)
    print(f"tighten toc styles={styled} paras={direct} refs={refs} -> {path}")


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        tighten(arg)
