@echo off
setlocal
cd /d "%~dp0"

where git >nul 2>&1
if errorlevel 1 (
  echo Git was not found. Install Git for Windows, then run update.bat again.
  pause
  exit /b 1
)

if not exist ".git\" (
  echo This folder is not a Git clone.
  echo Clone the WorkMemory repository first, then run install.bat once.
  pause
  exit /b 1
)

git pull --ff-only
if errorlevel 1 (
  echo Update stopped. Resolve local changes or Git errors, then try again.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Python environment not found. Run install.bat first.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo Code was updated, but dependency installation failed. Check the error and run update.bat again.
  pause
  exit /b 1
)

echo.
echo WorkMemory is up to date. Restart the app to use the new version.
pause
exit /b 0
