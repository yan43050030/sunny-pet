@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "P=..\1-Sunny\runtime\python.exe"
if not exist "%P%" goto missing
"%P%" -B -I -X utf8 setup\prepare.py %*
exit /b %errorlevel%
:missing
echo Please unzip the whole download first, keep both folders together, then run this file again.
pause
exit /b 1
