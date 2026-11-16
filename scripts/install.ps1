# Install AgentSys for the current user (folder install + shortcuts).
#
# Usage (from a release folder):
#   pwsh -File scripts\install.ps1 -Source D:\AgentSys\dist\AgentSys-0.1.1
#
# This is the ADR-010 "folder + shortcut" install. It does not require admin
# rights. For an MSI/NSIS installer, see ADR-012 and the Phase 1 backlog.

[CmdletBinding()]
param(
    [string]$Source = (Split-Path -Parent $PSScriptRoot),
    [string]$InstallDir = (Join-Path $env:LOCALAPPDATA "Programs\AgentSys")
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path (Join-Path $Source "AgentSysStart.bat"))) {
    throw "Source does not look like an AgentSys release: $Source"
}

Write-Host "Installing AgentSys -> $InstallDir"
if (Test-Path $InstallDir) {
    Remove-Item -Recurse -Force $InstallDir
}
New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
Copy-Item -Path (Join-Path $Source "*") -Destination $InstallDir -Recurse -Force

$startMenu = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
New-Item -ItemType Directory -Path $startMenu -Force | Out-Null
$shell = New-Object -ComObject WScript.Shell

$desktop = Join-Path ([Environment]::GetFolderPath("Desktop")) "AgentSys.lnk"
$shellIcon = Join-Path $InstallDir "app\desktop\AgentSysDesktop\AgentSysDesktop.exe,0"
$shortcut = $shell.CreateShortcut($desktop)
$shortcut.TargetPath = Join-Path $InstallDir "AgentSysStart.bat"
$shortcut.WorkingDirectory = $InstallDir
$shortcut.Description = "AgentSys local AI assistant"
$shortcut.IconLocation = $shellIcon
$shortcut.Save()

$start = Join-Path $startMenu "AgentSys.lnk"
$shortcut = $shell.CreateShortcut($start)
$shortcut.TargetPath = Join-Path $InstallDir "AgentSysStart.bat"
$shortcut.WorkingDirectory = $InstallDir
$shortcut.Description = "AgentSys local AI assistant"
$shortcut.IconLocation = $shellIcon
$shortcut.Save()

# Add/Remove Programs entry (per-user, no admin required).
$version = "0.1.1"
$versionFile = Join-Path $InstallDir "VERSION.txt"
if (Test-Path $versionFile) {
    $version = (Get-Content $versionFile -Raw).Trim()
}
$uninstallKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\AgentSys"
New-Item -Path $uninstallKey -Force | Out-Null
$props = @{
    DisplayName     = "AgentSys"
    DisplayVersion  = $version
    Publisher       = "AgentSys"
    InstallLocation = $InstallDir
    DisplayIcon     = Join-Path $InstallDir "AgentSysStart.bat"
    UninstallString = "pwsh -NoProfile -File `"$InstallDir\scripts\uninstall.ps1`""
    NoModify        = 1
    NoRepair        = 1
}
foreach ($k in $props.Keys) {
    New-ItemProperty -Path $uninstallKey -Name $k -Value $props[$k] -PropertyType String -Force | Out-Null
}

Write-Host "Installed. Shortcuts created on the desktop and Start Menu."
Write-Host "Add/Remove Programs entry registered: $uninstallKey"
Write-Host "Data remains under $env:LOCALAPPDATA\AgentSys."