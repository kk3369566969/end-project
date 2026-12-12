#!/usr/bin/env bash
# 一键生成全部交付文档（md → HTML → DOCX → 插图 → 页面设置 → 列宽）
# 依赖：python + python-docx + pillow + editor_sdk(html-to-doc)
#
# 用法：
#   bash tools/build_docs.sh              # 全部（设计文档 + 8 份课程报告 + 测试说明 + 手册）
#   bash tools/build_docs.sh 第3章        # 只重建文件名含「第3章」的文档
#   bash tools/build_docs.sh docs/项目设计文档.md   # 也可直接给 md 路径
set -euo pipefail
cd "$(dirname "$0")/.."

CONVERT_DIR="$(ls -d C:/Users/33695/.workbuddy/plugins/cache/workbuddy-builtin/workbuddy-docx/*/ | tail -1)"
CONVERT="${CONVERT_DIR}skills/html-to-doc/scripts/convert_doc.py"
FILTER="${1:-}"

build() {
  local md="$1"; shift
  local stem="${md%.md}"
  # 过滤：给了参数时只构建匹配的文件
  if [ -n "$FILTER" ]; then
    case "$md" in
      *"$FILTER"*) ;;
      *) return 0 ;;
    esac
  fi
  echo "=== $stem"
  python tools/md2html.py "$md" "$stem.html" "$@"
  python "$CONVERT" --html "$(pwd)/$stem.html" --output "$(pwd)/$stem.docx" > /tmp/convert.json 2>&1 || true
  python tools/insert_figures.py "$stem.docx" docs
  python tools/fix_page_setup.py "$stem.docx"
  python tools/tighten_toc.py "$stem.docx"
  python tools/tune_tables.py "$stem.docx"
}

# —— 项目设计文档 ——
build docs/项目设计文档.md \
  "课程名称：软件构造" \
  "项目名称：AI 辅助课堂同伴互评工具（Java 桌面版）" \
  "技术栈：Java 17 / Swing + FlatLaf / JDBC / MySQL 8（内置 H2）" \
  "构建与测试：Maven 3.9 / JUnit 5 / JaCoCo" \
  "文档性质：项目设计文档（配套 8 份课程报告）" \
  "交付日期：2026 年 11 月"

# —— 8 份课程报告（每章单独成册） ——
build "docs/课程报告/第2章-模块化设计与需求规格.md" \
  "课程名称：软件构造" \
  "报告性质：课程报告 · 第 2 章（教材 2.1~2.8）" \
  "项目名称：AI 辅助课堂同伴互评工具（Java 桌面版）" \
  "姓名：________　学号：________　班级：________" \
  "评分方式：按章单独评分" \
  "日期：2026 年 12 月"

build "docs/课程报告/第3章-面向对象的软件构造.md" \
  "课程名称：软件构造" \
  "报告性质：课程报告 · 第 3 章（教材 3.1~3.8）" \
  "项目名称：AI 辅助课堂同伴互评工具（Java 桌面版）" \
  "姓名：________　学号：________　班级：________" \
  "评分方式：按章单独评分" \
  "日期：2026 年 12 月"

build "docs/课程报告/第4章-数据处理的软件构造.md" \
  "课程名称：软件构造" \
  "报告性质：课程报告 · 第 4 章（教材 4.1~4.7）" \
  "项目名称：AI 辅助课堂同伴互评工具（Java 桌面版）" \
  "姓名：________　学号：________　班级：________" \
  "评分方式：按章单独评分" \
  "日期：2026 年 12 月"

build "docs/课程报告/第5章-软件测试与集成.md" \
  "课程名称：软件构造" \
  "报告性质：课程报告 · 第 5 章（教材 5.1~5.8）" \
  "项目名称：AI 辅助课堂同伴互评工具（Java 桌面版）" \
  "姓名：________　学号：________　班级：________" \
  "评分方式：按章单独评分" \
  "日期：2026 年 12 月"

build "docs/课程报告/第6章-软件重构与交付.md" \
  "课程名称：软件构造" \
  "报告性质：课程报告 · 第 6 章（教材 6.1~6.5）" \
  "项目名称：AI 辅助课堂同伴互评工具（Java 桌面版）" \
  "姓名：________　学号：________　班级：________" \
  "评分方式：按章单独评分" \
  "日期：2026 年 12 月"

build "docs/课程报告/第7章-GUI软件构造.md" \
  "课程名称：软件构造" \
  "报告性质：课程报告 · 第 7 章（教材 7.1~7.7）" \
  "项目名称：AI 辅助课堂同伴互评工具（Java 桌面版）" \
  "姓名：________　学号：________　班级：________" \
  "评分方式：按章单独评分" \
  "日期：2026 年 12 月"

build "docs/课程报告/第8章-应用数据库.md" \
  "课程名称：软件构造" \
  "报告性质：课程报告 · 第 8 章（教材 8.1~8.7）" \
  "项目名称：AI 辅助课堂同伴互评工具（Java 桌面版）" \
  "姓名：________　学号：________　班级：________" \
  "评分方式：按章单独评分" \
  "日期：2026 年 12 月"

build "docs/课程报告/第9章-基于复用的软件构造.md" \
  "课程名称：软件构造" \
  "报告性质：课程报告 · 第 9 章（教材 9.1~9.6）" \
  "项目名称：AI 辅助课堂同伴互评工具（Java 桌面版）" \
  "姓名：________　学号：________　班级：________" \
  "评分方式：按章单独评分" \
  "日期：2026 年 12 月"

# —— 测试说明与用户手册 ——
build docs/JUnit单元测试说明.md \
  "课程名称：软件构造" \
  "项目名称：AI 辅助课堂同伴互评工具（Java 桌面版）" \
  "测试框架：JUnit 5.10.2 + JaCoCo 0.8.12" \
  "用例总数：57（8 个测试类）" \
  "交付日期：2026 年 11 月"

build docs/用户操作手册.md \
  "课程名称：软件构造" \
  "项目名称：AI 辅助课堂同伴互评工具（Java 桌面版）" \
  "适用角色：教师 / 学生 / 管理员" \
  "对应版本：v1.0.0" \
  "编写日期：2026 年 11 月"

echo "全部完成"
