# -*- coding: utf-8 -*-
"""一键重建报告：HTML → docx（转换器）→ 排版后处理 → PDF（本机 Office 自动化）。

用法：python tools/build_report.py <html> <docx> <pdf>
"""
import subprocess
import sys
import time
import traceback

import win32com.client as win32

CONVERT = (
    r"C:\Users\33695\.workbuddy\plugins\cache\workbuddy-builtin\workbuddy-docx"
    r"\5.11.3-wb.43806934.gecace0f7.ha395516167d4\skills\html-to-doc\scripts\convert_doc.py"
)


def log(msg):
    print(msg, flush=True)


def convert(html, docx):
    log("[1/3] 转换 docx")
    subprocess.run(
        [sys.executable, CONVERT, "--html", html, "--output", docx, "--require-toc"],
        check=True,
    )


def polish(docx):
    log("[2/3] 排版后处理")
    subprocess.run([sys.executable, "tools/docx_polish.py", docx], check=True)


def export_pdf(docx, pdf):
    log("[3/3] 更新目录域并导出 PDF")
    app = win32.Dispatch("Word.Application")
    app.Visible = False
    app.DisplayAlerts = 0
    doc = None
    try:
        time.sleep(2)
        doc = app.Documents.Open(docx, ReadOnly=False, AddToRecentFiles=False)
        for i in range(1, doc.TablesOfContents.Count + 1):
            doc.TablesOfContents(i).Update()
        doc.Repaginate()
        pages = doc.ComputeStatistics(2)
        words = doc.ComputeStatistics(0)
        doc.SaveAs2(pdf, FileFormat=17)
        log(f"pages={pages} words={words}")
    finally:
        if doc is not None:
            doc.Close(False)
        app.Quit()


if __name__ == "__main__":
    html, docx, pdf = sys.argv[1], sys.argv[2], sys.argv[3]
    try:
        convert(html, docx)
        polish(docx)
        export_pdf(docx, pdf)
        log("DONE")
    except Exception:
        log("FAILED:\n" + traceback.format_exc())
        raise
