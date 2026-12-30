@echo off
setlocal
cd /d "%~dp0"

echo Starting Forensic Escape-Room Server...
start "ForensicServer" /min cmd /c "uv run uvicorn src.main:app --host 127.0.0.1 --port 8000"

timeout /t 3 /nobreak >nul

set "URL=http://localhost:8000"

if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" (
    start "" "%ProgramFiles%\Google\Chrome\Application\chrome.exe" --kiosk --app=%URL%
    goto :eof
)
if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" (
    start "" "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" --kiosk --app=%URL%
    goto :eof
)
if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" (
    start "" "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" --kiosk --app=%URL%
    goto :eof
)
if exist "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" (
    start "" "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" --kiosk --app=%URL%
    goto :eof
)

echo Could not auto-detect Chrome or Edge. Opening default browser...
start "" "%URL%"
