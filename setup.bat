@echo off
setlocal EnableDelayedExpansion

echo ========================================
echo  SENTINEL - Setup
echo ========================================
echo.

:: ── Find Python ──
set PYTHON=
for %%p in (python3.exe python.exe) do (
    if not defined PYTHON (
        where %%p >nul 2>&1 && set PYTHON=%%p
    )
)

:: Try Windows Store location as fallback
if not defined PYTHON (
    set WS_PATH=%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe
    if exist "!WS_PATH!" set PYTHON=!WS_PATH!
)

:: Try common install locations
if not defined PYTHON (
    for %%d in (
        "%USERPROFILE%\AppData\Local\Programs\Python\Python313\python.exe"
        "%USERPROFILE%\AppData\Local\Programs\Python\Python312\python.exe"
        "%USERPROFILE%\AppData\Local\Programs\Python\Python311\python.exe"
        "%USERPROFILE%\AppData\Local\Programs\Python\Python310\python.exe"
        "C:\Python313\python.exe"
        "C:\Python312\python.exe"
        "C:\Python311\python.exe"
        "C:\Python310\python.exe"
    ) do (
        if not defined PYTHON (
            if exist %%d set PYTHON=%%d
        )
    )
)

if not defined PYTHON (
    echo [ERROR] Python not found.
    echo.
    echo Please install Python from https://www.python.org/downloads/
    echo During install, CHECK the box: "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

echo [OK] Found Python: %PYTHON%

:: ── Verify Python works ──
"%PYTHON%" --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python found but failed to run: %PYTHON%
    pause
    exit /b 1
)

:: ── Install dependencies using "python -m pip" (avoids pip.exe PATH issues) ──
echo.
echo [*] Installing Python dependencies...
"%PYTHON%" -m pip install --upgrade pip --quiet
"%PYTHON%" -m pip install flask flask-cors psutil --quiet

if errorlevel 1 (
    echo.
    echo [ERROR] pip install failed.
    echo Try running this script as Administrator.
    pause
    exit /b 1
)

echo [OK] Python dependencies installed.

:: ── Install Node dependencies ──
echo.
echo [*] Installing Node dependencies...
where npm >nul 2>&1
if errorlevel 1 (
    echo [ERROR] npm not found. Install Node.js from https://nodejs.org/
    pause
    exit /b 1
)

npm install --quiet
if errorlevel 1 (
    echo [ERROR] npm install failed.
    pause
    exit /b 1
)

echo [OK] Node dependencies installed.

:: ── Write a launcher that uses the correct Python path ──
echo.
echo [*] Writing run.bat with detected Python path...
(
    echo @echo off
    echo start "" "%PYTHON%" "%~dp0backend\agent.py"
    echo timeout /t 2 /nobreak ^>nul
    echo npx electron .
) > "%~dp0run.bat"

echo [OK] run.bat created.

echo.
echo ========================================
echo  Setup complete!
echo  Run SENTINEL with:  run.bat
echo ========================================
echo.
pause
