@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

if not exist "target\infoseek.jar" (
  echo [InfoSeek] target\infoseek.jar not found, building with Maven...
  call mvn -q package -DskipTests
  if errorlevel 1 (
    echo [InfoSeek] Build failed. Please check Maven and network.
    pause
    exit /b 1
  )
)

echo [InfoSeek] Starting demo: seed site -^> crawl -^> index -^> http://127.0.0.1:8080
java -jar "target\infoseek.jar" demo %*
pause
