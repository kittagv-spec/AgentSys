@echo off
setlocal
title AgentSys

rem ------------------------------------------------------------------
rem AgentSys launcher
rem Starts two independent components:
rem   1. Backend API (FastAPI + Ollama chat)  -> http://127.0.0.1:8175
rem   2. UI server (static files, no Node)    -> http://127.0.0.1:8176
rem then opens the UI in the default browser.
rem Both windows stay minimized; closing them stops AgentSys.
rem ------------------------------------------------------------------

set BACKEND_DIR=D:\AgentSys\app\backend
set UI_DIR=D:\AgentSys\app\frontend\dist
set API_URL=http://127.0.0.1:8175
set UI_URL=http://127.0.0.1:8176

where python >nul 2>nul
if errorlevel 1 (
  echo [AgentSys] Python was not found on PATH. Install Python or fix PATH.
  pause
  exit /b 1
)

if not exist "%UI_DIR%\index.html" (
  echo [AgentSys] UI build not found in %UI_DIR%. Run "npm run build" in D:\AgentSys\app\frontend first.
  pause
  exit /b 1
)

rem --- backend: reuse if already running ------------------------------
powershell -NoProfile -Command "try { Invoke-RestMethod -Uri '%API_URL%/api/health' -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"
if errorlevel 1 (
  echo [AgentSys] Starting backend API on port 8175...
  start "AgentSys Backend" /min cmd /c "cd /d %BACKEND_DIR% && python -m uvicorn main:app --host 127.0.0.1 --port 8175"
  powershell -NoProfile -Command "$ok=$false; for($i=0;$i -lt 30;$i++){ try{ Invoke-RestMethod -Uri '%API_URL%/api/health' -TimeoutSec 1 | Out-Null; $ok=$true; break } catch { Start-Sleep -Milliseconds 500 } }; if($ok){ exit 0 } else { exit 1 }"
  if errorlevel 1 (
    echo [AgentSys] Backend did not come up. Check the minimized AgentSys Backend window for errors.
    pause
    exit /b 1
  )
) else (
  echo [AgentSys] Backend already running on port 8175.
)

rem --- UI server: reuse if already running ----------------------------
powershell -NoProfile -Command "try { $c=New-Object Net.Sockets.TcpClient('127.0.0.1',8176); $c.Close(); exit 0 } catch { exit 1 }"
if errorlevel 1 (
  echo [AgentSys] Starting UI server on port 8176...
  start "AgentSys UI" /min cmd /c "python -m http.server 8176 --bind 127.0.0.1 --directory %UI_DIR%"
  powershell -NoProfile -Command "$ok=$false; for($i=0;$i -lt 20;$i++){ try{ $c=New-Object Net.Sockets.TcpClient('127.0.0.1',8176); $c.Close(); $ok=$true; break } catch { Start-Sleep -Milliseconds 500 } }; if($ok){ exit 0 } else { exit 1 }"
  if errorlevel 1 (
    echo [AgentSys] UI server did not come up. Check the minimized AgentSys UI window for errors.
    pause
    exit /b 1
  )
) else (
  echo [AgentSys] UI server already running on port 8176.
)

echo [AgentSys] Ready - opening %UI_URL%
start "" %UI_URL%
exit /b 0
