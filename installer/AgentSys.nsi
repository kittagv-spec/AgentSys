; AgentSys NSIS installer (per-user, no admin).
; Build with: scripts\build_installer.ps1
; Requires NSIS (makensis) on PATH.

!define APPNAME "AgentSys"
!ifndef VERSION
  !define VERSION "0.1.1"
!endif

Name "${APPNAME} ${VERSION}"
OutFile "..\dist\AgentSys-${VERSION}-setup.exe"
InstallDir "$LOCALAPPDATA\Programs\AgentSys"
RequestExecutionLevel user
SetCompressor /SOLID lzma

Page directory
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles

Section "Install"
  SetOutPath "$INSTDIR"
  File /r "..\dist\AgentSys-${VERSION}\*.*"

  CreateShortcut "$DESKTOP\AgentSys.lnk" "$INSTDIR\AgentSysStart.bat"
  CreateDirectory "$SMPROGRAMS\AgentSys"
  CreateShortcut "$SMPROGRAMS\AgentSys\AgentSys.lnk" "$INSTDIR\AgentSysStart.bat"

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