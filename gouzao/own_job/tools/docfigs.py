# -*- coding: utf-8 -*-
"""生成课程报告（第 2~9 章）所需的示意图。

设计约束：图最终以 15.8cm 宽插入 A4 版心，因此「字号 / 画布宽度」决定可读性。
本文件统一用 1120 左右宽的画布 + 18~24px 字号（约 7~9pt），线宽 2~3px，
保证打印与屏幕阅读都能看清；文字行长按画布宽度手工控制，避免溢出。

输出（docs/img/）：
  fig-c2-modules.png      分层架构与依赖方向
  fig-c4-tabledriven.png  条件链与表驱动的对照
  fig-c5-testpyramid.png  测试分层与成本
  fig-c6-refactor.png     重构前后的结构对照
  fig-c7-gui-flow.png     GUI 分层与事件流
运行：python tools/docfigs.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from umlgen import ACCENT, BAND, HEAD, INK, LINE, MUTED, Pen  # noqa: E402

RED = "#a33b3b"
GREEN = "#2f6b46"


def head(p, text, sub=None):
    """图内不再重复「图 x-x 标题」——图注由 docx 在图下方统一给出。
    只保留一行说明文字（灰色），避免同一句话在图上和图注里出现两次。"""
    if sub:
        p.text(28, 20, sub, 17, fill=MUTED)


def note(p, x, y, lines, size=17):
    for i, line in enumerate(lines):
        p.text(x, y + i * 26, line, size, fill=MUTED)


# ============ 图 c2 分层架构 ============
def fig_modules():
    p = Pen(1120, 752)
    head(p, "图 2-2  模块分层与依赖方向", "依赖只能从「易变」指向「稳定」：ui → service → dao → 基础设施")

    x, w = 30, 600
    layers = [
        (82, 110, "表现层  ui（26 类 / 5 331 行）",
         ["LoginFrame · MainFrame · 5 个业务页面 · 7 个弹窗",
          "Theme 颜色字体 · Ui 构件工厂 · Icons 图标"]),
        (216, 110, "业务层  service（10 类 / 1 079 行）",
         ["Auth / Course / Assignment",
          "Submission / Allocation / Review / Statistics"]),
        (350, 100, "数据访问层  dao（接口）/ dao.jdbc（实现）",
         ["6 个 *Dao 接口 + AbstractJdbcDao 模板",
          "6 个 Jdbc 实现（服务层看不到 JDBC）"]),
        (474, 100, "基础设施  db / config / common",
         ["ConnectionProvider · 建表与种子数据",
          "AppConfig · AppHome · 日志与异常体系"]),
    ]
    for y, h, title, lines in layers:
        p.band(x, y, w, h, title, lines[0])
        p.text(x + 16, y + 68, lines[1], 17, fill=INK)

    for y0, y1, label in [(192, 216, "只调用服务方法，不写 SQL"),
                          (326, 350, "只依赖 DAO 接口，不 new 实现"),
                          (450, 474, "JDBC：连接、事务、资源关闭")]:
        p.arrow((x + 300, y0), (x + 300, y1), "assoc", width=3)
        p.text(x + 318, y0 + 1, label, 16, fill=ACCENT, bg=True)

    # 领域层
    dx, dw = 660, 430
    p.rect(dx, 82, dw, 492, fill="#fbfcfd", outline="#c9ced6", width=2)
    p.center(dx + dw // 2, 94, "domain 领域层（24 类 / 1 338 行）", 20, fill=ACCENT)
    rows = ["实体：User、Course、Assignment",
            "　　　RubricItem、Submission",
            "　　　ReviewTask、Review",
            "　　　ReviewScore",
            "枚举：Role、AssignmentStatus",
            "　　　ScoringMode",
            "读模型：SubmissionRow 等 5 个",
            "策略：ScoreCalculator 等 3 族",
            "校验：RubricValidator"]
    for i, line in enumerate(rows):
        p.text(dx + 18, 132 + i * 26, line, 17, fill=INK)
    p.line((dx + 16, 372), (dx + dw - 16, 372), width=2, dash=8)
    p.text(dx + 18, 386, "被各层引用，自己不引用任何层，", 17, fill=MUTED)
    p.text(dx + 18, 412, "可脱离界面与数据库单独测试。", 17, fill=MUTED)
    p.text(dx + 18, 452, "反例：service 若 import 了", 17, fill=RED)
    p.text(dx + 18, 478, "ui 的对话框，业务逻辑就再也", 17, fill=RED)
    p.text(dx + 18, 504, "没法脱离 Swing 测试——哪怕", 17, fill=RED)
    p.text(dx + 18, 530, "只有一处，整个分层也塌了。", 17, fill=RED)

    p.line((28, 606), (1092, 606), width=2)
    note(p, 28, 620, [
        "可 grep 的约束（比口号有效）：① ui 包内不出现 java.sql；② ai 包内不出现 com.peerreview.dao；",
        "③ Theme 之外不出现 new Color(。三条都能用一条命令验证，三个月后依然成立。",
    ])
    p.text(28, 712, "量化：包级循环依赖 0 个；7 个服务共依赖 13 个 DAO，平均出度 1.9。", 18, fill=GREEN)
    p.save("fig-c2-modules.png")


# ============ 图 c4 表驱动 ============
def fig_tabledriven():
    p = Pen(1120, 780)
    head(p, "图 4-1  条件链与表驱动：同一份规则的两写法", "以作业状态迁移（4 状态 / 5 条合法迁移）为例")

    p.rect(24, 78, 526, 566, fill="#fdfbfb", outline="#d8c4c4", width=2)
    p.text(42, 90, "重构前：if / else if 链", 20, fill=RED)
    p.text(42, 120, "ReviewService.changeStatus(...)", 16, fill=MUTED)

    boxes = [("if (当前 == DRAFT)", "目标必须是 PUBLISHED"),
             ("else if (当前 == PUBLISHED)", "目标 ∈ {DRAFT, CLOSED}"),
             ("else if (当前 == ALLOCATED)", "目标必须是 CLOSED"),
             ("else { 已是 CLOSED }", "直接抛异常")]
    for i, (cond, detail) in enumerate(boxes):
        y = 152 + i * 88
        p.rect(42, y, 486, 62, fill="white", outline=LINE, width=2)
        p.text(56, y + 8, cond, 17)
        p.text(72, y + 34, detail, 16, fill=MUTED)
        if i < 3:
            p.arrow((285, y + 62), (285, y + 84), "plain", width=2)

    p.text(42, 520, "新增状态「已归档」要改 3 处：", 17, fill=RED)
    p.text(42, 548, "① 加一个 else if　② 两个旧分支补目标", 16, fill=RED)
    p.text(42, 576, "③ 提示文案", 16, fill=RED)
    p.text(42, 608, "提示与分支耦合，改一处漏一处。", 16, fill=MUTED)

    p.rect(574, 78, 522, 566, fill="#fbfdfc", outline="#c4d8cc", width=2)
    p.text(592, 90, "重构后：查表", 20, fill=GREEN)
    p.text(592, 120, "TRANSITIONS : EnumMap<状态, Set<状态>>", 16, fill=MUTED)

    cols = [592, 748, 906]
    heads = ["当前状态", "允许迁移到", "提示语义"]
    p.rect(592, 150, 486, 34, fill=HEAD, outline=LINE, width=2)
    for i, h in enumerate(heads):
        p.text(cols[i] + 8, 156, h, 16)
    data = [("DRAFT", "PUBLISHED", "草稿只能发布"),
            ("PUBLISHED", "DRAFT, CLOSED", "撤回或结束"),
            ("ALLOCATED", "CLOSED", "互评中只能结束"),
            ("CLOSED", "—（空集）", "终态")]
    for j, row in enumerate(data):
        y = 184 + j * 38
        p.rect(592, y, 486, 38, fill="white", outline=LINE, width=2)
        for i, cell in enumerate(row):
            p.text(cols[i] + 8, y + 8, cell, 16)

    p.arrow((830, 342), (830, 372), "assoc", width=2)
    p.rect(592, 372, 486, 104, fill="white", outline=LINE, width=2)
    p.text(604, 380, "if (!TRANSITIONS.getOrDefault(cur,", 16)
    p.text(620, 404, "　　Set.of()).contains(target))", 16)
    p.text(620, 430, "　　throw new ValidationException(...);", 16)
    p.text(604, 450, "// 状态名自动进提示，新增只加一行", 14, fill=MUTED)

    p.text(592, 486, "新增状态「已归档」只改 1 行：", 17, fill=GREEN)
    p.text(592, 514, "TRANSITIONS.put(CLOSED, Set.of(ARCHIVED));", 15, fill=GREEN)
    p.text(592, 550, "校验代码一行不动，提示自动带上", 16, fill=MUTED)
    p.text(592, 576, "中英文状态名。", 16, fill=MUTED)

    p.line((24, 672), (1096, 672), width=2)
    note(p, 28, 688, [
        "判断依据不是「现在有几行」，而是「这类变更会不会再发生」：状态机一定会长，为它留结构是投资；",
        "只会用一次的规则写成表，反而多一层间接——表驱动也有边界。",
    ])
    p.save("fig-c4-tabledriven.png")


# ============ 图 c5 测试金字塔 ============
def fig_testpyramid():
    p = Pen(1120, 728)
    head(p, "图 5-1  测试分层：50 个用例的分布与成本", "越靠下越便宜、越稳定；越靠上越接近真实使用，但维护成本高")

    cx = 400
    tiers = [
        (100, 82, 210, 290, "界面级 · 人工", "10 张截图 + 人工比对", RED),
        (182, 82, 310, 380, "集成级 · 8 例", "WorkflowIntegrationTest（H2）", ACCENT),
        (264, 82, 400, 470, "服务级 · 13 例", "AuthServiceTest（内存 DAO）", ACCENT),
        (346, 96, 490, 620, "单元 / 协议级 · 29 例", "计分 5 · 分配 5 · 细则 4 · AppHome 4 · AI 11", GREEN),
    ]
    for y, h, tw, bw, title, detail, color in tiers:
        p.d.polygon([(cx - tw // 2, y), (cx + tw // 2, y),
                     (cx + bw // 2, y + h), (cx - bw // 2, y + h)],
                    fill="white", outline=color, width=3)
        p.center(cx, y + 12, title, 19, fill=color)
        p.center(cx, y + 44, detail, 15, fill=INK if color != RED else MUTED)

    notes = [(152, 145, "不装 MySQL：H2 以 MySQL 模式运行"),
             (234, 190, "不联网：本地 HttpServer 桩服务"),
             (316, 235, "不依赖 EDT：策略与校验是纯函数"),
             (400, 310, "界面 0% 覆盖是取舍，不是遗漏")]
    for y, half, text in notes:
        p.line((cx + half + 6, y), (704, y), width=2, dash=6, fill="#b9bec6")
        p.text(712, y - 10, text, 16, fill=MUTED)

    p.text(712, 476, "为什么界面不做自动化？", 18, fill=ACCENT)
    p.text(712, 506, "AssertJ-Swing 需额外依赖；", 16, fill=MUTED)
    p.text(712, 532, "robot 脚本换分辨率就红。", 16, fill=MUTED)
    p.text(712, 558, "把时间投在「业务规则 100%", 16, fill=MUTED)
    p.text(712, 584, "可测」上更划算。", 16, fill=MUTED)

    p.line((28, 640), (1092, 640), width=2)
    p.text(28, 656, "成本：mvn test 全量 50 例约 4.0 秒；覆盖率（JaCoCo 0.8.12）", 18)
    note(p, 28, 692, [
        "全量行 29.4%（被 5 331 行界面稀释）／非界面包 71.9%／domain.scoring 92.5%／domain.allocation 95.7%",
    ], size=16)
    p.save("fig-c5-testpyramid.png")


# ============ 图 c6 重构前后 ============
def fig_refactor():
    p = Pen(1120, 760)
    head(p, "图 6-1  重构的结构对照：计分逻辑从服务中剥离",
         "R1 的目标不是「代码好看」，而是让「新增一种计分方式」变便宜")

    p.rect(24, 86, 486, 500, fill="#fdfbfb", outline="#d8c4c4", width=2)
    p.text(42, 96, "重构前", 20, fill=RED)
    p.text(42, 126, "ReviewService.submit(...)  约 180 行", 16, fill=MUTED)
    blocks = [("① 参数校验", "字数、区间、归属，与计分同一方法"),
              ("② 计分（if-else）", "两套分支，含除零风险"),
              ("③ 落库", "review + review_score 两张表"),
              ("④ 日志", "记录评审人与总分")]
    for i, (title, detail) in enumerate(blocks):
        y = 158 + i * 82
        p.rect(42, y, 450, 64, fill="white", outline=LINE, width=2)
        p.text(56, y + 8, title, 17)
        p.text(56, y + 36, detail, 15, fill=MUTED)

    p.text(42, 496, "改一处要通读全文；计分无法脱离", 16, fill=RED)
    p.text(42, 522, "数据库单测；新增方式必须改服务。", 16, fill=RED)
    p.text(42, 556, "180 行里，真正的「计分」只有 20 行。", 16, fill=MUTED)

    p.arrow((520, 330), (592, 330), "assoc", width=3)
    p.text(528, 286, "R1 提取接口", 17, fill=ACCENT)
    p.text(528, 350, "+ 多态替换条件", 16, fill=ACCENT)

    p.rect(602, 86, 494, 500, fill="#fbfdfc", outline="#c4d8cc", width=2)
    p.text(620, 96, "重构后", 20, fill=GREEN)
    p.text(620, 126, "ReviewService.submit(...)  约 78 行", 16, fill=MUTED)
    steps = [("① validate(...)", "规则留在服务层，抛 ValidationException"),
             ("② ScoreCalculator.calculate", "接口在 domain，实现可替换"),
             ("③ 同事务写两表", "模板方法藏在 AbstractJdbcDao"),
             ("④ 日志", "不变")]
    for i, (title, detail) in enumerate(steps):
        y = 158 + i * 82
        p.rect(620, y, 460, 64, fill="white", outline=LINE, width=2)
        p.text(634, y + 8, title, 17)
        p.text(634, y + 36, detail, 15, fill=MUTED)

    p.text(620, 496, "新增方式 = 新增 1 个类 + 注册表 1 行；", 16, fill=GREEN)
    p.text(620, 522, "计分可脱离数据库单测（5 例）。", 16, fill=GREEN)

    p.line((24, 612), (1096, 612), width=2)
    note(p, 28, 628, [
        "纪律：① 先补测试再动结构；② 一次只做一种改变（混提过一次，3 个集成测试失败）；③ 重构后功能必须一致——",
        "同一组输入对比新旧实现，总分都是 82.5 才删旧方法。",
    ], size=16)
    p.save("fig-c6-refactor.png")


# ============ 图 c7 GUI 事件流 ============
def fig_gui():
    p = Pen(1200, 660)
    head(p, "图 7-1  Swing 界面的分层与一次「打分提交」的事件流",
         "页面只声明「显示什么、点了做什么」，规则与 SQL 都不在界面里")

    cols = [(24, 360, "View（ui 包）", [
        "MainFrame → 5 个 Page",
        "ReviewDialog / AiAssistDialog",
        "只做三件事：",
        "① 组装组件（Ui 工厂）",
        "② 收回输入，转业务对象",
        "③ 调服务，摆出读模型",
        "不写 SQL、不算总分。",
        "列表用 SimpleTableModel，",
        "只声明列标题与取值函数。"]),
        (414, 360, "Service（业务层）", [
        "ReviewService.submit",
        "　校验 → 策略 → 算分 → 落库",
        "总分唯一计算点：",
        "　ScoreCalculator",
        "返回读模型 record：",
        "　ReviewRow / TaskRow",
        "异常是中文提示：",
        "　ValidationException",
        "界面拿到「评语至少 10 字」，",
        "而不是 SQLException。"]),
        (804, 360, "DAO / DB（数据层）", [
        "ReviewDao.insert(review)",
        "ReviewDao.insertScores",
        "AbstractJdbcDao",
        "　.inTransaction(...)",
        "→ 两表同事务，异常回滚",
        "PreparedStatement 绑定，",
        "无字符串拼接 SQL。",
        "两类实现：Jdbc*Dao / 内存",
        "同一份 DDL 跑 MySQL / H2。"])]
    for x, w, title, lines in cols:
        p.rect(x, 82, w, 330, fill="#fbfcfd", outline="#c9ced6", width=2)
        p.center(x + w // 2, 92, title, 19, fill=ACCENT)
        for i, line in enumerate(lines):
            p.text(x + 16, 126 + i * 26, line, 16, fill=INK)

    for x0, x1 in [(384, 414), (774, 804)]:
        p.arrow((x0, 220), (x1, 220), "plain", width=2)
        p.text(x0 - 2, 192, "调用", 15, fill=ACCENT)

    # 返回路径走外圈，避免横穿 Service 列的文字
    p.line((984, 412), (984, 446), width=2)
    p.line((984, 446), (204, 446), width=2)
    p.arrow((204, 446), (204, 412), "plain", width=2)
    p.text(420, 452, "读模型回填，表格刷新", 15, fill=ACCENT, bg=True)

    p.line((24, 490), (1176, 490), width=2)
    p.text(28, 502, "线程：", 17)
    p.rect(90, 496, 520, 74, fill=BAND, outline="#c9ced6", width=2)
    p.text(104, 504, "EDT（事件分发线程）", 17, fill=ACCENT)
    p.text(104, 532, "ActionListener → 校验 → 起后台任务 → 返回", 15, fill=MUTED)
    p.rect(640, 496, 536, 74, fill=BAND, outline="#c9ced6", width=2)
    p.text(654, 504, "后台线程（SwingWorker）", 17, fill=ACCENT)
    p.text(654, 532, "HTTP 2.2s → done() 检查 closed 再回写", 15, fill=MUTED)
    note(p, 28, 596, [
        "代价：跨线程回写必须显式同步；窗口关闭后迟到的 done() 要丢弃，否则操作已销毁组件。",
    ], size=16)
    p.save("fig-c7-gui-flow.png")


if __name__ == "__main__":
    fig_modules()
    fig_tabledriven()
    fig_testpyramid()
    fig_refactor()
    fig_gui()
