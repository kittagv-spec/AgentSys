@echo off
setlocal
title AgentSys

rem In a release or install folder, launch the bundled desktop shell.
set "APP_EXE=%~dp0app\desktop\AgentSysDesktop\AgentSysDesktop.exe"
if exist "%APP_EXE%" goto start_app

rem From the source folder, use VERSION to launch the matching latest release.
set "VERSION_FILE=%~dp0VERSION"
if not exist "%VERSION_FILE%" set "VERSION_FILE=%~dp0VERSION.txt"
if exist "%VERSION_FILE%" (
    for /f "usebackq delims=" %%V in ("%VERSION_FILE%") do set "APP_VERSION=%%V"
)
if defined APP_VERSION set "APP_EXE=%~dp0dist\AgentSys-%APP_VERSION%\app\desktop\AgentSysDesktop\AgentSysDesktop.exe"

if not exist "%APP_EXE%" (
    echo.
    echo [AgentSys] Desktop executable missing:
    echo "%APP_EXE%"
    echo.
    echo Please reinstall AgentSys or contact support.
    pause
    exit /b 1
)

:start_app
start "" "%APP_EXE%"
exit /b 0
