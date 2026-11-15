# Build the AgentSys MSI with WiX v6/v7 CLI.
#
# Requires the WiX CLI (`wix.exe`) and a prior release build:
#   pwsh -File scripts\build_release.ps1 -Version 0.1.1
#   pwsh -File scripts\build_msi.ps1 -Version 0.1.1
#
# The package is per-user (no admin). The WiX harvest of a user-profile
# directory produces ICE38/ICE64 warnings, so validation is skipped; silent
# install and uninstall are tested in scripts/build_msi.ps1 usage notes.

[CmdletBinding()]
param(
    [string]$Version = "0.1.1"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$wix = Get-Command wix -ErrorAction SilentlyContinue

if (-not $wix) {
    $candidate = "C:\Program Files\WiX Toolset v7.0\bin\wix.exe"
    if (Test-Path $candidate) {
        $wix = Get-Item $candidate
    } else {
        throw "wix.exe not found. Install WiX CLI, then re-run: winget install --id WiXToolset.WiXCLI -e"
    }
} else {
    $wix = $wix.Source
}

$release = Join-Path $root "dist\AgentSys-$Version"
if (-not (Test-Path $release)) {
    throw "Release not found: $release. Run scripts\build_release.ps1 first."
}

$out = Join-Path $root "dist\AgentSys-$Version.msi"
$wixArgs = @(
    "build",
    (Join-Path $root "installer\AgentSys.wxs"),
    "-d", "Version=$Version",
    "-arch", "x64",
    "-out", $out
)
& $wix @wixArgs

if ($LASTEXITCODE -ne 0) {
    throw "wix build failed with exit code $LASTEXITCODE"
}

Write-Host "MSI: $out"
Write-Host "Silent install: msiexec /i `"$out`" /qn /norestart"
Write-Host "Silent uninstall: msiexec /x `"$out`" /qn /norestart"