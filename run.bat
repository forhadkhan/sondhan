@echo off
rem Starts Sondhan on Windows 10. Run setup.bat once before this.
cd /d "%~dp0"
if not exist venv\Scripts\activate.bat (
  echo Run setup.bat first.
  pause
  exit /b 1
)
set PYTHONUTF8=1
call venv\Scripts\activate.bat
start "" http://127.0.0.1:8000/en/
echo Sondhan is running at http://127.0.0.1:8000/en/   (close this window or press Ctrl+C to stop)
python manage.py runserver 127.0.0.1:8000
pause
