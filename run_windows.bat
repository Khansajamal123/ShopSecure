@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel% equ 0 (
    set "PYTHON=py"
) else (
    where python >nul 2>nul
    if %errorlevel% equ 0 (
        set "PYTHON=python"
    ) else (
        echo Python was not found. Install Python 3.10 or newer and enable the Python launcher.
        pause
        exit /b 1
    )
)

%PYTHON% -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo Failed to install project dependencies.
    pause
    exit /b 1
)

%PYTHON% app.py
pause
