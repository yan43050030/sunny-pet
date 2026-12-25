@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "P=Sunny-Desktop\1-Sunny\runtime\python.exe"
if not exist "%P%" goto missing
"%P%" -B -I -X utf8 build\lily.py %*
exit /b %errorlevel%
:missing
echo Please run build-sunny.cmd first, then run this file again.
pause
exit /b 1
