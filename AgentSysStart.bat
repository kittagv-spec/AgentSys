@echo off
setlocal
title AgentSys

set "APP_EXE=%~dp0app\desktop\AgentSysDesktop\AgentSysDesktop.exe"

if not exist "%APP_EXE%" (
    echo.
    echo [AgentSys] Desktop executable missing:
    echo "%APP_EXE%"
    echo.
    echo Please reinstall AgentSys or contact support.
    pause
    exit /b 1
)

start "" "%APP_EXE%"
exit /b 0