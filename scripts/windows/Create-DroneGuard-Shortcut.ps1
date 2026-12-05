# Creates a "DroneGuard V5" shortcut on the Windows desktop that starts the application with no terminal.
# Run once from Windows PowerShell:   powershell -ExecutionPolicy Bypass -File Create-DroneGuard-Shortcut.ps1
# It copies DroneGuard.vbs to %LOCALAPPDATA%\DroneGuard and points the shortcut at it. Nothing else is changed.
# STATUS: not yet run on the benchmark PC.
param([string]$WslPath = "~/DroneGuard-V5")
$target = Join-Path $env:LOCALAPPDATA "DroneGuard"
New-Item -ItemType Directory -Force -Path $target | Out-Null
$vbs = Join-Path $target "DroneGuard.vbs"
(Get-Content (Join-Path $PSScriptRoot "DroneGuard.vbs")) -replace 'Const DG_PATH = ".*"', ('Const DG_PATH = "' + $WslPath + '"') | Set-Content $vbs
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath("Desktop")) "DroneGuard V5.lnk"))
$shortcut.TargetPath = "wscript.exe"
$shortcut.Arguments = '"' + $vbs + '"'
$shortcut.Description = "DroneGuard V5 (simulation only)"
$shortcut.IconLocation = "shell32.dll,13"
$shortcut.Save()
Write-Host "Shortcut created on the desktop. Double-click 'DroneGuard V5' to start."
