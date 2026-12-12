@echo off
rem ============================================================
rem  WKX2's MBTI 本地预览：起一个只读静态服务器并打开浏览器
rem  用法：双击本文件；按 Ctrl+C 结束
rem  地址：http://127.0.0.1:8642/index.html
rem  说明：直接双击 dist\index.html（file://）也能看，但字体与脚本
rem        在部分浏览器下会被 CORS 策略限制，用 http:// 最稳。
rem ============================================================
setlocal
chcp 65001 >nul
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo [x] 找不到 python：请安装 Python 3.10+ 并加入 PATH
  goto :end
)

if not exist "dist\index.html" (
  echo [!] 还没有 dist\，先构建：python build\build.py
  goto :end
)

start "" "http://127.0.0.1:8642/index.html"
echo 服务已启动：http://127.0.0.1:8642/index.html
echo 按 Ctrl+C 结束。
python -m http.server 8642 --directory dist

:end
pause
