@echo off
setlocal
title AgentSys

rem ------------------------------------------------------------------
rem AgentSys launcher
rem Starts the local backend (FastAPI + Ollama chat) and opens the UI.
rem The backend window stays minimized; closing it stops AgentSys.
rem ------------------------------------------------------------------

set BACKEND_DIR=D:\AgentSys\app\backend
set URL=http://127.0.0.1:8000

where python >nul 2>nul
if errorlevel 1 (
  echo [AgentSys] Python was not found on PATH. Install Python or fix PATH.
  pause
  exit /b 1
)

rem Already running? Just open the UI.
powershell -NoProfile -Command "try { Invoke-RestMethod -Uri '%URL%/api/health' -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"
if not errorlevel 1 (
  echo [AgentSys] Backend already running - opening UI.
  start "" %URL%
  exit /b 0
)

echo [AgentSys] Starting backend...
start "AgentSys Backend" /min cmd /c "cd /d %BACKEND_DIR% && python -m uvicorn main:app --host 127.0.0.1 --port 8000"

rem Wait up to ~15 s for the health endpoint to answer.
powershell -NoProfile -Command "$ok=$false; for($i=0;$i -lt 30;$i++){ try{ Invoke-RestMethod -Uri '%URL%/api/health' -TimeoutSec 1 | Out-Null; $ok=$true; break } catch { Start-Sleep -Milliseconds 500 } }; if($ok){ exit 0 } else { exit 1 }"
if errorlevel 1 (
  echo [AgentSys] Backend did not come up. Check the minimized AgentSys Backend window for errors.
  pause
  exit /b 1
)

echo [AgentSys] Ready - opening %URL%
start "" %URL%
exit /b 0
