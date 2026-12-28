@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
    python dock_windows.py
) else (
    py -3 dock_windows.py
)
if errorlevel 1 pause
