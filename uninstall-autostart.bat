@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $task=Get-ScheduledTask -TaskName 'WorkMemory AI' -ErrorAction SilentlyContinue; if (-not $task) { Write-Output 'WorkMemory AI auto-start task is not installed.'; exit 2 }; Unregister-ScheduledTask -TaskName 'WorkMemory AI' -Confirm:$false; if (Get-ScheduledTask -TaskName 'WorkMemory AI' -ErrorAction SilentlyContinue) { throw 'Task still exists.' }; Write-Output 'WorkMemory AI auto-start removed.'"
if errorlevel 1 (
  echo Could not confirm removal of the auto-start task.
  pause
  exit /b 1
)
pause
