@echo off
setlocal
set PYTHONUTF8=1
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call Install.cmd
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" run_studio.py
if errorlevel 1 pause
