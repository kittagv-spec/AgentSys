# Uninstall AgentSys for the current user.
#
# Usage:
#   pwsh -File scripts\uninstall.ps1
#   pwsh -File scripts\uninstall.ps1 -RemoveData
#
# -RemoveData also deletes %LOCALAPPDATA%\AgentSys (conversations, settings,
# logs, token). Off by default so chat history is not lost by accident.

[CmdletBinding()]
param(
    [switch]$RemoveData,
    [string]$InstallDir = (Join-Path $env:LOCALAPPDATA "Programs\AgentSys")
)

$ErrorActionPreference = "Continue"

$desktop = Join-Path ([Environment]::GetFolderPath("Desktop")) "AgentSys.lnk"
$startMenu = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\AgentSys.lnk"

foreach ($link in @($desktop, $startMenu)) {
    if (Test-Path $link) {
        Remove-Item -Force $link
        Write-Host "Removed shortcut: $link"
    }
}

if (Test-Path $InstallDir) {
    Remove-Item -Recurse -Force $InstallDir
    Write-Host "Removed install dir: $InstallDir"
}

$uninstallKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\AgentSys"
if (Test-Path $uninstallKey) {
    Remove-Item -Path $uninstallKey -Recurse -Force
    Write-Host "Removed Add/Remove Programs entry."
}

if ($RemoveData) {
    $data = Join-Path $env:LOCALAPPDATA "AgentSys"
    if (Test-Path $data) {
        Remove-Item -Recurse -Force $data
        Write-Host "Removed data dir: $data"
    }
} else {
    Write-Host "Kept data at $env:LOCALAPPDATA\AgentSys (use -RemoveData to delete)."
}

Write-Host "Uninstall complete."