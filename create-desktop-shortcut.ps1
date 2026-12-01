$ErrorActionPreference = 'Stop'
$projectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$launcher = Join-Path $projectDir 'launch-dashboard.vbs'
$icon = Join-Path $projectDir 'assets\workmemory.ico'
$pythonw = Join-Path $projectDir '.venv\Scripts\pythonw.exe'
if (-not (Test-Path -LiteralPath $pythonw)) { throw 'Jalankan install.bat terlebih dahulu.' }
if (-not (Test-Path -LiteralPath $launcher)) { throw 'File launcher-dashboard.vbs tidak ditemukan.' }
if (-not (Test-Path -LiteralPath $icon)) { throw 'Ikon WorkMemory tidak ditemukan.' }
$desktop = [Environment]::GetFolderPath('Desktop')
$shortcutPath = Join-Path $desktop 'WorkMemory AI.lnk'
$wsh = New-Object -ComObject WScript.Shell
$shortcut = $wsh.CreateShortcut($shortcutPath)
$shortcut.TargetPath = "$env:SystemRoot\System32\wscript.exe"
$shortcut.Arguments = '"' + $launcher + '"'
$shortcut.WorkingDirectory = $projectDir
$shortcut.IconLocation = "$icon,0"
$shortcut.Description = 'Jalankan WorkMemory AI dan buka dashboard lokal'
$shortcut.Save()
Write-Output "Shortcut dibuat: $shortcutPath"
