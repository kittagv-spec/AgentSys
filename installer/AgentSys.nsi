; AgentSys 0.1.2 frozen installer (per-user, no admin).

!define APPNAME "AgentSys"
!ifndef VERSION
  !define VERSION "0.1.2"
!endif

Name "${APPNAME} ${VERSION}"
OutFile "..\dist\AgentSys-${VERSION}-setup.exe"
InstallDir "$LOCALAPPDATA\Programs\AgentSys"
RequestExecutionLevel user
SetCompressor /SOLID lzma
Icon "..\assets\icon.ico"
UninstallIcon "..\assets\icon.ico"

Page directory
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles

Section "Install"
  SetOutPath "$INSTDIR"
  File "..\dist\AgentSys-${VERSION}\AgentSysStart.bat"
  File "..\dist\AgentSys-${VERSION}\VERSION.txt"
  File "..\dist\AgentSys-${VERSION}\MicrosoftEdgeWebView2Setup.exe"

  SetOutPath "$INSTDIR\app\desktop\AgentSysDesktop"
  File /r "..\dist\AgentSys-${VERSION}\app\desktop\AgentSysDesktop\*"

  SetOutPath "$INSTDIR\app\backend\AgentSysBackend"
  File /r "..\dist\AgentSys-${VERSION}\app\backend\AgentSysBackend\*"

  SetOutPath "$INSTDIR\app\frontend\dist"
  File /r "..\dist\AgentSys-${VERSION}\app\frontend\dist\*"

  SetOutPath "$INSTDIR\scripts"
  File "..\dist\AgentSys-${VERSION}\scripts\install.ps1"
  File "..\dist\AgentSys-${VERSION}\scripts\uninstall.ps1"

  ; Verify WebView2 Evergreen Runtime before completing installation.
  ; Check both registry views and both machine/user registrations.
  StrCpy $0 ""

  SetRegView 32
  ReadRegStr $0 HKLM "SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}" "pv"
  StrCmp $0 "" 0 webview2_ready
  ReadRegStr $0 HKCU "Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}" "pv"
  StrCmp $0 "" 0 webview2_ready

  SetRegView 64
  ReadRegStr $0 HKLM "SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}" "pv"
  StrCmp $0 "" 0 webview2_ready
  ReadRegStr $0 HKCU "Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}" "pv"
  StrCmp $0 "" 0 webview2_ready

  DetailPrint "WebView2 Runtime missing. Installing Microsoft Evergreen Runtime..."
  ExecWait '"$INSTDIR\MicrosoftEdgeWebView2Setup.exe" /silent /install' $1

  ; Recheck registry after installation.
  StrCpy $0 ""
  SetRegView 32
  ReadRegStr $0 HKLM "SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}" "pv"
  StrCmp $0 "" 0 webview2_ready
  ReadRegStr $0 HKCU "Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}" "pv"
  StrCmp $0 "" 0 webview2_ready

  SetRegView 64
  ReadRegStr $0 HKLM "SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}" "pv"
  StrCmp $0 "" 0 webview2_ready
  ReadRegStr $0 HKCU "Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}" "pv"
  StrCmp $0 "" 0 webview2_ready

  MessageBox MB_ICONSTOP|MB_OK "Microsoft WebView2 Runtime installation failed. AgentSys cannot continue without WebView2. Installer exit code: $1"
  Abort

webview2_ready:
  DetailPrint "Microsoft WebView2 Runtime is available."
  SetRegView 32
  CreateShortcut "$DESKTOP\AgentSys.lnk" "$INSTDIR\app\desktop\AgentSysDesktop\AgentSysDesktop.exe"
  CreateDirectory "$SMPROGRAMS\AgentSys"
  CreateShortcut "$SMPROGRAMS\AgentSys\AgentSys.lnk" "$INSTDIR\app\desktop\AgentSysDesktop\AgentSysDesktop.exe"

  WriteUninstaller "$INSTDIR\uninstall.exe"

  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "DisplayName" "${APPNAME}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "Publisher" "AgentSys"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "UninstallString" "$INSTDIR\uninstall.exe"
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\AgentSys.lnk"
  Delete "$SMPROGRAMS\AgentSys\AgentSys.lnk"
  RMDir "$SMPROGRAMS\AgentSys"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}"
  RMDir /r "$INSTDIR"
SectionEnd
