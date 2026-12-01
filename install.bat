@echo off
setlocal
cd /d "%~dp0"
set "PY_CMD=py -3"
where py >nul 2>&1
if errorlevel 1 set "PY_CMD=python"
%PY_CMD% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,11) else 1)"
if errorlevel 1 (
  echo Python 3.11 or newer was not found. Install 64-bit Python and try again.
  pause
  exit /b 1
)
if not exist .venv %PY_CMD% -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0create-desktop-shortcut.ps1"
if errorlevel 1 echo Desktop shortcut could not be created. Run create-desktop-shortcut.ps1 later if needed.
echo.
echo Installation complete. Use the WorkMemory AI desktop icon or run start.bat.
echo Auto-start at Windows sign-in is optional. Run install-autostart.bat to enable it.
pause
exit /b 0
:fail
echo Installation failed. Check the error above.
pause
exit /b 1
