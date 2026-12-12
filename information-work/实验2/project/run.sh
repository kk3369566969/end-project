#!/usr/bin/env bash
# 用法：./run.sh [语料] [端口]
#   life（默认）  日常内容语料 112 篇（新浪新闻 + 果壳），已建索引则直接启动
#   demo          内置示例站点 18 页，现场抓取并建索引，离线可用
#   real          技术博客语料 80 页（ruanyifeng.com），已建索引则直接启动
set -e
cd "$(dirname "$0")"

# Git Bash / MSYS 下跑的是 Windows 版 java，默认沿用 ANSI 代码页（GBK），
# 而终端是 UTF-8，中文会乱码；这里显式对齐成 UTF-8。
JOPTS="-Dfile.encoding=UTF-8 -Dsun.stdout.encoding=UTF-8 -Dsun.stderr.encoding=UTF-8"

if [ ! -f target/infoseek.jar ]; then
  echo "[InfoSeek] target/infoseek.jar 不存在，使用 Maven 打包…"
  mvn -q package -DskipTests
fi

MODE="${1:-life}"

case "$MODE" in
  life)
    PORT="${2:-8080}"
    if [ ! -d data-life/index ]; then
      echo "[InfoSeek] data-life 索引不存在，先抓取日常语料（新浪新闻 + 果壳）…"
      java $JOPTS -Ddata.dir=data-life -jar target/infoseek.jar crawl \
        --seeds=https://news.sina.com.cn/,https://www.guokr.com/ --max=70 --depth=2
      java $JOPTS -Ddata.dir=data-life -jar target/infoseek.jar index
    fi
    echo "[InfoSeek] 启动日常内容语料（索引 112 篇）：http://127.0.0.1:${PORT}"
    exec java $JOPTS -Ddata.dir=data-life -jar target/infoseek.jar serve --port="${PORT}"
    ;;
  real)
    PORT="${2:-8080}"
    if [ ! -d data-real/index ]; then
      echo "[InfoSeek] data-real 索引不存在，先抓取技术博客语料（ruanyifeng.com）…"
      java $JOPTS -Ddata.dir=data-real -jar target/infoseek.jar crawl \
        --seeds=https://www.ruanyifeng.com/blog/index.html --max=80 --depth=2
      java $JOPTS -Ddata.dir=data-real -jar target/infoseek.jar index
    fi
    echo "[InfoSeek] 启动技术博客语料（索引 80 篇）：http://127.0.0.1:${PORT}"
    exec java $JOPTS -Ddata.dir=data-real -jar target/infoseek.jar serve --port="${PORT}"
    ;;
  demo)
    echo "[InfoSeek] 启动演示：示例站点 → 抓取 → 建索引 → http://127.0.0.1:8080"
    exec java $JOPTS -jar target/infoseek.jar demo "${@:2}"
    ;;
  *)
    cat <<'EOF'
[InfoSeek] 未知参数。可用：
  ./run.sh                    日常内容 112 篇（默认）
  ./run.sh demo               内置示例 18 页（离线，现场抓取建索引）
  ./run.sh real               技术博客 80 页
  ./run.sh demo --port=8081   其它参数原样传给 demo 子命令
EOF
    exit 1
    ;;
esac
