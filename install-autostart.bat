@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo Run install.bat first.
  pause
  exit /b 1
)
set "WORKMEMORY_DIR=%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $action=New-ScheduledTaskAction -Execute (Join-Path $env:WORKMEMORY_DIR '.venv\Scripts\pythonw.exe') -Argument '-m workmemory.run' -WorkingDirectory $env:WORKMEMORY_DIR; $trigger=New-ScheduledTaskTrigger -AtLogOn -User ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name); $settings=New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -DontStopOnIdleEnd -ExecutionTimeLimit ([TimeSpan]::Zero); Register-ScheduledTask -TaskName 'WorkMemory AI' -Action $action -Trigger $trigger -Settings $settings -Description 'Start WorkMemory AI local desktop activity agent at sign-in' -Force | Out-Null; $task=Get-ScheduledTask -TaskName 'WorkMemory AI'; if (-not $task) { throw 'Task Scheduler did not return the registered task.' }; if ($task.Settings.DisallowStartIfOnBatteries -or $task.Settings.StopIfGoingOnBatteries) { throw 'Task Scheduler still blocks operation on battery.' }; Write-Output ('Registered: ' + $task.TaskName + ' (' + $task.State + '); battery and idle stops disabled.')"
if errorlevel 1 (
  echo Could not install auto-start. The task was not confirmed by Task Scheduler.
  pause
  exit /b 1
)
echo Auto-start task registered for this Windows account.
echo It starts at sign-in. Remove it with uninstall-autostart.bat.
pause
