# Build a portable AgentSys release (folder + ZIP).
#
# This is the ADR-010 "folder + shortcut" distribution: no MSI/NSIS, no code
# signing. A full installer remains a Phase 1/2 decision.
#
# Usage:
#   pwsh -File scripts/build_release.ps1 -Version 0.1.1

[CmdletBinding()]
param(
    [string]$Version = "0.1.1",
    [string]$OutputDir = "D:\AgentSys\dist"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$stage = Join-Path $OutputDir "AgentSys-$Version"

Write-Host "Building AgentSys $Version -> $stage"

if (Test-Path $stage) {
    Remove-Item -Recurse -Force $stage
}
New-Item -ItemType Directory -Path $stage -Force | Out-Null

function Copy-Tree {
    param([string]$Source, [string]$Destination)
    New-Item -ItemType Directory -Path $Destination -Force | Out-Null
    Copy-Item -Path (Join-Path $Source "*") -Destination $Destination -Recurse -Force
}

Copy-Tree (Join-Path $root "app\backend") (Join-Path $stage "app\backend")
Copy-Tree (Join-Path $root "app\desktop") (Join-Path $stage "app\desktop")

New-Item -ItemType Directory -Path (Join-Path $stage "app\frontend") -Force | Out-Null
Copy-Item -Path (Join-Path $root "app\frontend\dist") `
    -Destination (Join-Path $stage "app\frontend\dist") -Recurse -Force

Copy-Item -Path (Join-Path $root "AgentSysStart.bat") -Destination $stage -Force

New-Item -ItemType Directory -Path (Join-Path $stage "scripts") -Force | Out-Null
Copy-Item -Path (Join-Path $root "scripts\install.ps1") -Destination (Join-Path $stage "scripts") -Force
Copy-Item -Path (Join-Path $root "scripts\uninstall.ps1") -Destination (Join-Path $stage "scripts") -Force
Set-Content -Path (Join-Path $stage "VERSION.txt") -Value $Version -Encoding UTF8

# Remove generated caches and test-only files from the release.
Get-ChildItem -Path $stage -Recurse -Directory -Filter "__pycache__" |
    Remove-Item -Recurse -Force
Get-ChildItem -Path $stage -Recurse -File -Include "*.pyc", "test_*.py" |
    Remove-Item -Force

$zip = Join-Path $OutputDir "AgentSys-$Version-win-x64.zip"
if (Test-Path $zip) {
    Remove-Item -Force $zip
}
Compress-Archive -Path (Join-Path $stage "*") -DestinationPath $zip

Write-Host "Release folder: $stage"
Write-Host "Release archive: $zip"