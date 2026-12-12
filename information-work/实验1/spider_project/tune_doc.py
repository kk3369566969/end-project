# -*- coding: utf-8 -*-
"""tune_doc.py - 用 Word COM 更新目录域、导出 PDF 并统计页数"""
import os
import sys

import win32com.client as win32

DOCX = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else
                       os.path.join(os.path.dirname(__file__), "..",
                                    "实验一_网络爬虫工具的使用与定制_实验报告.docx"))
PDF = os.path.splitext(DOCX)[0] + ".pdf"

word = win32.DispatchEx("Word.Application")
word.Visible = False
word.DisplayAlerts = 0
try:
    doc = word.Documents.Open(DOCX, ReadOnly=False)
    # 更新所有域（目录、页码）
    doc.Fields.Update()
    for toc in doc.TablesOfContents:
        toc.Update()
    doc.Repaginate()
    pages = doc.ComputeStatistics(2)      # wdStatisticPages
    words = doc.ComputeStatistics(0)
    chars = doc.ComputeStatistics(3)
    doc.Save()
    doc.ExportAsFixedFormat(PDF, 17)      # wdExportFormatPDF
    doc.Close(False)
    print(f"pages={pages} words={words} chars={chars}")
    print("pdf:", PDF)
finally:
    word.Quit()
