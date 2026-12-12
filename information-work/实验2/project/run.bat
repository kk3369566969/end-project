@echo off
setlocal
cd /d "%~dp0"

rem Java prints in the console code page (file.encoding). On zh-CN cmd that is
rem GBK(936) and everything just works. Only when the window was switched to
rem UTF-8 (chcp 65001) do we need to tell the JVM to emit UTF-8 as well.
set "JOPTS="
for /f "tokens=2 delims=:" %%a in ('chcp') do set "CP=%%a"
if "%CP: =%"=="65001" set "JOPTS=-Dfile.encoding=UTF-8 -Dsun.stdout.encoding=UTF-8 -Dsun.stderr.encoding=UTF-8"

if not exist "target\infoseek.jar" (
  echo [InfoSeek] target\infoseek.jar not found, building with Maven...
  call mvn -q package -DskipTests
  if errorlevel 1 (
    echo [InfoSeek] Build failed. Please check Maven and network.
    pause
    exit /b 1
  )
)

rem Usage: run.bat [corpus] [port]
rem   life (default)   112 pages of daily content (news + life science)
rem   demo             built-in seed site, 18 pages, crawls and indexes on the fly (offline)
rem   real             80 pages of a tech blog
set "CORPUS=%~1"
if "%CORPUS%"=="" goto :life
if /i "%CORPUS%"=="demo" goto :demo
if /i "%CORPUS%"=="life" goto :life
if /i "%CORPUS%"=="real" goto :real

echo [InfoSeek] Unknown argument "%CORPUS%".
goto :usage

:demo
echo [InfoSeek] Starting demo: seed site -^> crawl -^> index -^> http://127.0.0.1:8080
java %JOPTS% -jar "target\infoseek.jar" demo %2 %3 %4 %5
goto :done

:life
set "PORT=%~2"
if "%PORT%"=="" set "PORT=8080"
if not exist "data-life\index" (
  echo [InfoSeek] data-life index not found, crawling daily content first...
  java %JOPTS% -Ddata.dir=data-life -jar "target\infoseek.jar" crawl --seeds=https://news.sina.com.cn/,https://www.guokr.com/ --max=70 --depth=2
  if errorlevel 1 goto :fail
  java %JOPTS% -Ddata.dir=data-life -jar "target\infoseek.jar" index
  if errorlevel 1 goto :fail
)
echo [InfoSeek] Serving daily content corpus (112 docs): http://127.0.0.1:%PORT%
java %JOPTS% -Ddata.dir=data-life -jar "target\infoseek.jar" serve --port=%PORT%
goto :done

:real
set "PORT=%~2"
if "%PORT%"=="" set "PORT=8080"
if not exist "data-real\index" (
  echo [InfoSeek] data-real index not found, crawling tech blog first...
  java %JOPTS% -Ddata.dir=data-real -jar "target\infoseek.jar" crawl --seeds=https://www.ruanyifeng.com/blog/index.html --max=80 --depth=2
  if errorlevel 1 goto :fail
  java %JOPTS% -Ddata.dir=data-real -jar "target\infoseek.jar" index
  if errorlevel 1 goto :fail
)
echo [InfoSeek] Serving tech blog corpus (80 docs): http://127.0.0.1:%PORT%
java %JOPTS% -Ddata.dir=data-real -jar "target\infoseek.jar" serve --port=%PORT%
goto :done

:usage
echo.
echo   run.bat                    daily content, 112 pages (default)
echo   run.bat demo               built-in seed site, 18 pages (offline, full crawl)
echo   run.bat real               tech blog, 80 pages
echo   run.bat life --port=8081   extra args are passed to the chosen corpus
echo.
pause
exit /b 1

:fail
echo [InfoSeek] Crawl or index failed. Check the network and retry.
pause
exit /b 1

:done
pause
