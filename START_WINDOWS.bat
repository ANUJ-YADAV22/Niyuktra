@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -m venv .venv
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo Open http://127.0.0.1:8000 after the server starts.
".venv\Scripts\python.exe" main.py serve
goto :eof
:fail
echo Setup failed. Check Python installation and internet connectivity, then see README.md.
pause
