#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if [ ! -f target/infoseek.jar ]; then
  echo "[InfoSeek] target/infoseek.jar 不存在，使用 Maven 打包…"
  mvn -q package -DskipTests
fi

echo "[InfoSeek] 启动演示：示例站点 → 抓取 → 建索引 → http://127.0.0.1:8080"
exec java -jar target/infoseek.jar demo "$@"
