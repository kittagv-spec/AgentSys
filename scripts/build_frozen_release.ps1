[CmdletBinding()]
param(
    [string]$Version = ""
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if ([string]::IsNullOrWhiteSpace($Version)) {
    $Version = (Get-Content (Join-Path $Root "VERSION" -ErrorAction Stop) -Raw).Trim()
}

if ($Version -notmatch '^\d+\.\d+\.\d+([.-][0-9A-Za-z.-]+)?$') {
    throw "Invalid release version: $Version"
}

$FrontendProject = Join-Path $Root "app\frontend"
$PackagePath = Join-Path $FrontendProject "package.json"
$LockPath = Join-Path $FrontendProject "package-lock.json"

# Synchronize only root package version fields, preserving dependency versions.
$PackageText = [System.IO.File]::ReadAllText($PackagePath)
$PackagePattern = '("version"\s*:\s*")[^"]+(")'
if ([regex]::Matches($PackageText, $PackagePattern).Count -ne 1) {
    throw "Unexpected package.json version structure."
}
$PackageText = [regex]::Replace($PackageText, $PackagePattern, [System.Text.RegularExpressions.MatchEvaluator]{
    param($m)
    $m.Groups[1].Value + $Version + $m.Groups[2].Value
}, 1)
[System.IO.File]::WriteAllText($PackagePath, $PackageText, [System.Text.UTF8Encoding]::new($false))

$LockText = [System.IO.File]::ReadAllText($LockPath)
$script:LockVersionCount = 0
$LockText = [regex]::Replace($LockText, $PackagePattern, [System.Text.RegularExpressions.MatchEvaluator]{
    param($m)
    $script:LockVersionCount++
    if ($script:LockVersionCount -le 2) {
        return $m.Groups[1].Value + $Version + $m.Groups[2].Value
    }
    return $m.Value
})
if ($script:LockVersionCount -lt 2) {
    throw "package-lock.json does not contain the expected root version fields."
}
[System.IO.File]::WriteAllText($LockPath, $LockText, [System.Text.UTF8Encoding]::new($false))

# Validate JSON and synchronized versions with Node.
node -e "const fs=require('fs');const p=JSON.parse(fs.readFileSync(process.argv[1],'utf8'));const l=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const v=process.argv[3];if(p.version!==v||l.version!==v||l.packages[''].version!==v)process.exit(2);" $PackagePath $LockPath $Version
if ($LASTEXITCODE -ne 0) { throw "Frontend version synchronization/JSON validation failed." }

$BuildRoot = Join-Path $Root ".build"
$Stage = Join-Path $Root "dist\AgentSys-$Version"

$DesktopPython = Join-Path $BuildRoot "desktop312\Scripts\python.exe"
$BackendPython = Join-Path $BuildRoot "backend313\Scripts\python.exe"

$DesktopSource = Join-Path $Root "app\desktop\run.py"
$BackendSource = Join-Path $Root "app\desktop\sidecar.py"
$FrontendSource = Join-Path $Root "app\frontend\dist"

if (!(Test-Path $DesktopPython)) { throw "Desktop build environment missing." }
if (!(Test-Path $BackendPython)) { throw "Backend build environment missing." }
if (!(Test-Path $DesktopSource)) { throw "Desktop entry point missing." }
if (!(Test-Path $BackendSource)) { throw "Backend entry point missing." }
if (!(Test-Path $FrontendSource)) { throw "Frontend distribution missing." }
# Download and verify Microsoft's official WebView2 Evergreen Bootstrapper.
$WebView2Bootstrapper = Join-Path $BuildRoot "MicrosoftEdgeWebView2Setup.exe"
$WebView2Download = "https://go.microsoft.com/fwlink/p/?LinkId=2124703"

$DownloadRequired = $true

if (Test-Path $WebView2Bootstrapper) {
    $ExistingSignature = Get-AuthenticodeSignature $WebView2Bootstrapper
    if ($ExistingSignature.Status -eq "Valid" -and
        $ExistingSignature.SignerCertificate.Subject -match "Microsoft") {
        $DownloadRequired = $false
        Write-Host "Using previously verified WebView2 bootstrapper."
    }
}

if ($DownloadRequired) {
    Write-Host "Downloading Microsoft WebView2 Evergreen Bootstrapper..."
    Remove-Item $WebView2Bootstrapper -Force -ErrorAction SilentlyContinue

    Invoke-WebRequest -Uri $WebView2Download `
        -OutFile $WebView2Bootstrapper `
        -UseBasicParsing

    if (!(Test-Path $WebView2Bootstrapper)) {
        throw "WebView2 bootstrapper download failed."
    }
}

$WebView2Signature = Get-AuthenticodeSignature $WebView2Bootstrapper

if ($WebView2Signature.Status -ne "Valid" -or
    $WebView2Signature.SignerCertificate.Subject -notmatch "Microsoft") {
    throw "WebView2 bootstrapper signature verification failed. Status: $($WebView2Signature.Status)"
}

Write-Host "WebView2 bootstrapper signature verified." -ForegroundColor Green

if (Test-Path $Stage) {
    throw "Release already exists: $Stage. Refusing to overwrite."
}

$DesktopDist = Join-Path $Stage "app\desktop"
$BackendDist = Join-Path $Stage "app\backend"
$FrontendDist = Join-Path $Stage "app\frontend\dist"

New-Item -ItemType Directory -Path $DesktopDist -Force | Out-Null
New-Item -ItemType Directory -Path $BackendDist -Force | Out-Null
New-Item -ItemType Directory -Path $FrontendDist -Force | Out-Null

$DesktopWork = Join-Path $BuildRoot "pyinstaller-desktop"
$BackendWork = Join-Path $BuildRoot "pyinstaller-backend"

Remove-Item $DesktopWork,$BackendWork -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "`n========== BUILD BACKEND =========="

$BackendArgs = @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--clean",
    "--onedir",
    "--console",
    "--name", "AgentSysBackend",
    "--distpath", $BackendDist,
    "--workpath", $BackendWork,
    "--specpath", (Join-Path $BuildRoot "spec-backend"),
    "--paths", (Join-Path $Root "app\backend"),
    "--icon", (Join-Path $Root "assets\icon.ico"),
    "--collect-all", "plyer",
    "--collect-all", "pypdf",
    "--collect-all", "cryptography",
    "--collect-all", "openpyxl",
    "--collect-all", "docx",
    "--collect-all", "tzdata",
    "--hidden-import", "uvicorn.logging",
    "--hidden-import", "uvicorn.loops.auto",
    "--hidden-import", "uvicorn.protocols.http.auto",
    "--hidden-import", "uvicorn.lifespan.on",
    $BackendSource
)

& $BackendPython @BackendArgs

if ($LASTEXITCODE -ne 0) {
    throw "Backend PyInstaller build failed."
}

Write-Host "`n========== BUILD DESKTOP =========="

$DesktopArgs = @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--clean",
    "--onedir",
    "--windowed",
    "--name", "AgentSysDesktop",
    "--distpath", $DesktopDist,
    "--workpath", $DesktopWork,
    "--specpath", (Join-Path $BuildRoot "spec-desktop"),
    "--paths", (Join-Path $Root "app\desktop"),
    "--icon", (Join-Path $Root "assets\icon.ico"),
    "--collect-all", "webview",
    "--collect-all", "clr_loader",
    "--collect-all", "pythonnet",
    "--hidden-import", "clr",
    "--hidden-import", "webview.platforms.edgechromium",
    $DesktopSource
)

& $DesktopPython @DesktopArgs

if ($LASTEXITCODE -ne 0) {
    throw "Desktop PyInstaller build failed."
}

Write-Host "`n========== COPY FRONTEND =========="

Copy-Item (Join-Path $FrontendSource "*") $FrontendDist -Recurse -Force

Write-Host "`n========== COPY INSTALLATION SCRIPTS =========="

New-Item -ItemType Directory -Path (Join-Path $Stage "scripts") -Force | Out-Null

Copy-Item (Join-Path $Root "scripts\install.ps1") (Join-Path $Stage "scripts") -Force
Copy-Item (Join-Path $Root "scripts\uninstall.ps1") (Join-Path $Stage "scripts") -Force
Copy-Item (Join-Path $Root "AgentSysStart.bat") $Stage -Force
Copy-Item $WebView2Bootstrapper (Join-Path $Stage 'MicrosoftEdgeWebView2Setup.exe') -Force

Set-Content (Join-Path $Stage "VERSION.txt") $Version -Encoding UTF8

Write-Host "`n========== CHECK RELEASE CONTENTS =========="

$DesktopExe = Join-Path $DesktopDist "AgentSysDesktop\AgentSysDesktop.exe"
$BackendExe = Join-Path $BackendDist "AgentSysBackend\AgentSysBackend.exe"

if (!(Test-Path $DesktopExe)) { throw "Desktop executable missing." }
if (!(Test-Path $BackendExe)) { throw "Backend executable missing." }

$Zip = Join-Path $Root "dist\AgentSys-$Version-win-x64.zip"

if (Test-Path $Zip) {
    throw "Archive already exists: $Zip"
}

Compress-Archive -Path (Join-Path $Stage "*") -DestinationPath $Zip

Write-Host "`n========== RELEASE BUILD COMPLETE =========="
Write-Host "Release: $Stage"
Write-Host "Archive: $Zip"
Write-Host "Desktop: $DesktopExe"
Write-Host "Backend: $BackendExe"

# Build NSIS installer using the known installation path.
$NSIS = "${env:ProgramFiles(x86)}\NSIS\makensis.exe"

if (Test-Path $NSIS) {
    Write-Host "`n========== BUILD NSIS INSTALLER =========="
    & $NSIS "/DVERSION=$Version" (Join-Path $Root "installer\AgentSys.nsi")

    if ($LASTEXITCODE -ne 0) {
        throw "NSIS installer compilation failed."
    }
} else {
    Write-Warning "NSIS executable not found. Release folder and ZIP were created."
}

