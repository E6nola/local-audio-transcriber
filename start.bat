@echo off
title Local Audio Transcriber
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Python not found!
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    echo Make sure to check "Add python.exe to PATH" during installation.
    echo.
    pause
    exit /b 1
)

python -c "import faster_whisper" >nul 2>nul
if errorlevel 1 (
    echo Installing faster-whisper ^(one-time setup^)...
    python -m pip install faster-whisper
    if errorlevel 1 (
        echo Failed to install faster-whisper.
        pause
        exit /b 1
    )
    echo.
)

python "%~dp0transcribe.py"
echo.
pause
