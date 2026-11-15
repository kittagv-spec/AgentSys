# Import cloud API keys from a local .env into Windows Credential Manager.
#
# AgentSys adapters read keys from Credential Manager only (never .env).
# This script is a one-time migration helper. It never prints key values.
#
# Usage:
#   pwsh -File scripts\import_cloud_keys.ps1 -EnvFile D:\Keys\.env

[CmdletBinding()]
param(
    [string]$EnvFile = "D:\Keys\.env"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $EnvFile)) {
    throw "Env file not found: $EnvFile"
}

$targets = @{
    GEMINI_API_KEY    = "AgentSys-Gemini"
    OPENAI_API_KEY    = "AgentSys-OpenAI"
    ANTHROPIC_API_KEY = "AgentSys-Anthropic"
}

$imported = @()
$seen = @{}
Get-Content $EnvFile | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z0-9_]+)\s*=\s*(.+?)\s*$') {
        $name = $matches[1]
        $value = $matches[2].Trim().Trim('"').Trim("'")
        if ($targets.ContainsKey($name) -and $value) {
            $target = $targets[$name]
            if ($seen.ContainsKey($target)) {
                return  # the same key repeated in the file would be imported twice
            }
            $seen[$target] = $true
            & cmdkey.exe "/generic:$target" "/user:AgentSys" "/pass:$value" | Out-Null
            if ($LASTEXITCODE -eq 0) {
                $imported += $target
            } else {
                Write-Warning "Failed to import $target"
            }
        }
    }
}

Write-Host "Imported credential targets: $($imported -join ', ')"
Write-Host "Verify with: cmdkey /list | findstr AgentSys"