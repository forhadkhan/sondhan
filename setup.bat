@echo off
rem Sondhan: one-time setup for Windows 10. Double-click this file, or run it in Command Prompt.
rem Needs Python 3.12 or newer (64-bit) with "Add python.exe to PATH" ticked.
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.12 or newer from https://www.python.org/downloads/windows/
  echo and tick "Add python.exe to PATH" in the installer. Then run this file again.
  pause
  exit /b 1
)
set PYTHONUTF8=1
if not exist venv (
  echo Sondhan setup: creating the virtual environment...
  python -m venv venv || goto :fail
)
call venv\Scripts\activate.bat || goto :fail
python -m pip install --upgrade pip >nul
echo Installing packages (needs internet, one time)...
pip install -r requirements.txt || goto :fail
if not exist .env copy .env.sample .env >nul
python manage.py migrate || goto :fail
python manage.py setup_demo || goto :fail
echo.
echo Sondhan setup finished. Double-click run.bat to start the website.
pause
exit /b 0
:fail
echo.
echo Something went wrong. Read the message above, then see docs\RUN-ON-WINDOWS.md (Troubleshooting).
pause
exit /b 1
