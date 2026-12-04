@echo off
setlocal
cd /d "%~dp0.."
title Stop BaseDraft

set "APPDIR="
set "APPDIR=app"
if defined APPDIR cd /d "%APPDIR%"

if not exist "data\server.pid" (
  echo BaseDraft is not running.
  timeout /t 2 >nul
  exit /b 0
)
set /p PID=<data\server.pid
echo Stopping BaseDraft (PID %PID%)...
taskkill /PID %PID% /F >nul 2>nul
del /q "data\server.pid" >nul 2>nul
echo Stopped.
timeout /t 2 >nul
