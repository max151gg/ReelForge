@echo off
setlocal
set PYTHONUTF8=1
cd /d "%~dp0"
".venv\Scripts\python.exe" -m scripts.check
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pytest -q
exit /b %errorlevel%
