# AgentSys Phase 0 - hardware inventory. Run in PowerShell: .\hw_inventory.ps1
# Writes agentsys_hw.txt next to the script. Share its contents.
$out = Join-Path $PSScriptRoot 'agentsys_hw.txt'
& {
  "== CPU"
  Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed | Format-List
  "== RAM sticks (SMBIOSMemoryType 24 = DDR3, 26 = DDR4; two sticks in matching slots = dual channel)"
  Get-CimInstance Win32_PhysicalMemory | Select-Object BankLabel,DeviceLocator,@{n='GB';e={$_.Capacity/1GB}},Speed,ConfiguredClockSpeed,SMBIOSMemoryType | Format-Table -AutoSize
  "== Disks"
  Get-PhysicalDisk | Select-Object FriendlyName,MediaType,BusType,@{n='GB';e={[math]::Round($_.Size/1GB)}} | Format-Table -AutoSize
  "== Free space on C:"
  Get-PSDrive C | Select-Object @{n='FreeGB';e={[math]::Round($_.Free/1GB,1)}},@{n='UsedGB';e={[math]::Round($_.Used/1GB,1)}} | Format-List
  "== Windows"
  Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber,@{n='FreeRAM_GB';e={[math]::Round($_.FreePhysicalMemory/1MB,1)}},@{n='TotalRAM_GB';e={[math]::Round($_.TotalVisibleMemorySize/1MB,1)}} | Format-List
  "== Power plan (should be High performance / Balanced, not Power saver)"
  powercfg /getactivescheme
  "== Ollama"
  try { ollama --version } catch { "ollama not found on PATH" }
  try { ollama list } catch { }
} *>&1 | Tee-Object -FilePath $out
Write-Host "`nSaved to $out"
