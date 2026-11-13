@echo off
setlocal
title AgentSys

rem ------------------------------------------------------------------
rem AgentSys launcher - starts the desktop app.
rem One pythonw process, no terminal windows: the UI window, backend API
rem (127.0.0.1:8175) and UI server (127.0.0.1:8176) all live inside the
rem app process. Closing the AgentSys window exits everything.
rem ------------------------------------------------------------------

set APP_PY=D:\AgentSys\app\desktop\run.py

where pythonw >nul 2>nul
if errorlevel 1 (
  echo [AgentSys] Python was not found on PATH. Install Python or fix PATH.
  pause
  exit /b 1
)

if not exist "%APP_PY%" (
  echo [AgentSys] App entry point missing: %APP_PY%
  pause
  exit /b 1
)

if not exist "D:\AgentSys\app\frontend\dist\index.html" (
  echo [AgentSys] UI build missing. Run "npm run build" in D:\AgentSys\app\frontend first.
  pause
  exit /b 1
)

start "" pythonw "%APP_PY%"
exit /b 0
