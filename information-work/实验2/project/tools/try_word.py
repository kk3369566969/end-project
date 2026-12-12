# -*- coding: utf-8 -*-
"""尝试用本机 COM 自动导出 PDF，逐步打印以定位失败点。"""
import sys
import time
import traceback

import win32com.client as win32


def log(msg):
    print(msg, flush=True)


docx = sys.argv[1]
pdf = sys.argv[2]

try:
    log("a: dispatch")
    app = win32.Dispatch("Word.Application")
    log(f"b: app={app.Name} v{app.Version}")
    app.Visible = False
    app.DisplayAlerts = 0
    log("c: props set")
    time.sleep(3)

    log("d: open")
    doc = app.Documents.Open(docx, ReadOnly=False, AddToRecentFiles=False)
    log(f"e: opened {doc.Name}, toc={doc.TablesOfContents.Count}")
    time.sleep(2)

    for i in range(1, doc.TablesOfContents.Count + 1):
        doc.TablesOfContents(i).Update()
    log("f: toc updated")
    doc.Repaginate()
    log(f"g: pages={doc.ComputeStatistics(2)} words={doc.ComputeStatistics(0)}")
    doc.SaveAs2(pdf, FileFormat=17)
    log("i: pdf exported")
    doc.Close(False)
    app.Quit()
    log("j: done")
except Exception:
    log("FAILED:\n" + traceback.format_exc())
    try:
        app.Quit()
    except Exception:
        pass
