# Build the NSIS installer for AgentSys.
#
# Requires NSIS (makensis) on PATH and a prior release build:
#   pwsh -File scripts\build_release.ps1 -Version 0.1.1
#   pwsh -File scripts\build_installer.ps1 -Version 0.1.1
#
# If makensis is missing, this script prints the install command and exits 1.
# MSI/WiX is not built: no .NET SDK is installed on this machine.

[CmdletBinding()]
param(
    [string]$Version = "0.1.1"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$makensis = Get-Command makensis -ErrorAction SilentlyContinue

if (-not $makensis) {
    Write-Warning "makensis not found. Install NSIS, then re-run:"
    Write-Warning "  winget install --id NSIS.NSIS -e --accept-package-agreements --accept-source-agreements"
    exit 1
}

$release = Join-Path $root "dist\AgentSys-$Version"
if (-not (Test-Path $release)) {
    throw "Release not found: $release. Run scripts\build_release.ps1 first."
}

& $makensis.Source "/DVERSION=$Version" (Join-Path $root "installer\AgentSys.nsi")
if ($LASTEXITCODE -ne 0) {
    throw "makensis failed with exit code $LASTEXITCODE"
}

Write-Host "Installer: $(Join-Path $root "dist\AgentSys-$Version-setup.exe")"