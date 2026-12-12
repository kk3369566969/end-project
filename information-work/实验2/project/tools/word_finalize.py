# -*- coding: utf-8 -*-
"""更新目录域、压缩目录样式、重分页、统计页数并导出 PDF。

用法：python tools/word_finalize.py <docx> <pdf> [--toc-compact]
"""
import sys
import time

import win32com.client as win32
from docx import Document
from docx.shared import Pt

WD_STAT_PAGES = 2
WD_FORMAT_PDF = 17


def _run_once(docx_path, pdf_path):
    word = win32.gencache.EnsureDispatch("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    doc = None
    try:
        doc = word.Documents.Open(docx_path, ReadOnly=False)
        for i in range(1, doc.TablesOfContents.Count + 1):
            doc.TablesOfContents(i).Update()
        if doc.Fields.Count:
            doc.Fields.Update()
        doc.Repaginate()
        pages = doc.ComputeStatistics(WD_STAT_PAGES)
        words = doc.ComputeStatistics(0)
        chars = doc.ComputeStatistics(3)
        doc.Save()
        doc.SaveAs2(pdf_path, FileFormat=WD_FORMAT_PDF)
        return pages, words, chars
    finally:
        if doc is not None:
            doc.Close(False)
        word.Quit()


def compact_toc_file(path):
    """直接改样式表：目录条目行距收紧、字号微调，避免目录溢出成半空页。"""
    doc = Document(path)
    spec = {
        "toc1": (11.0, 14.0, 3.0, 0.0),
        "toc2": (10.5, 13.0, 0.0, 0.0),
    }
    hit = []
    for style in doc.styles:
        key = style.name.lower().replace(" ", "")
        if key in spec:
            size, line, before, after = spec[key]
            pf = style.paragraph_format
            pf.line_spacing = Pt(line)
            pf.space_before = Pt(before)
            pf.space_after = Pt(after)
            style.font.size = Pt(size)
            hit.append(style.name)
    doc.save(path)
    return hit


def main(docx_path, pdf_path, toc_compact=False):
    if toc_compact:
        print("toc styles:", compact_toc_file(docx_path))

    last = None
    for attempt in range(3):
        try:
            pages, words, chars = _run_once(docx_path, pdf_path)
            print(f"pages={pages} words={words} chars={chars}")
            return
        except Exception as exc:  # COM 忙时重试
            last = exc
            time.sleep(3)
    raise SystemExit(f"Word 自动化失败：{last}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--toc-compact" in sys.argv)
