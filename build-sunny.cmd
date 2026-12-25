@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist "build\build.ps1" (
  echo Please unzip the whole download first, then run this file again.
  pause
  exit /b 1
)
if "%~1"=="" (
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "build\build.ps1"
) else (
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "build\build.ps1" -Official "%~1"
)
set "CODE=%errorlevel%"
echo.
if not defined SUNNY_NO_PAUSE pause
exit /b %CODE%
