@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"

title Manim Studio - Khoi Chay Cuc Bo (Windows)

echo ============================================================
echo   Manim Studio - Dang chuan bi moi truong Windows...
echo ============================================================
echo.

set "PY_CMD="

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>&1
    if not errorlevel 1 (
        set "PY_CMD=.venv\Scripts\python.exe"
    )
)

if not defined PY_CMD (
    where py >nul 2>&1
    if not errorlevel 1 (
        py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>&1
        if not errorlevel 1 (
            set "PY_CMD=py -3"
        )
    )
)

if not defined PY_CMD (
    where python >nul 2>&1
    if not errorlevel 1 (
        python -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>&1
        if not errorlevel 1 (
            set "PY_CMD=python"
        )
    )
)

if not defined PY_CMD (
    where python3 >nul 2>&1
    if not errorlevel 1 (
        python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>&1
        if not errorlevel 1 (
            set "PY_CMD=python3"
        )
    )
)

if not defined PY_CMD (
    echo [Thong bao] May ban chua cai Python >= 3.9.
    where winget >nul 2>&1
    if not errorlevel 1 (
        echo Dang thu cai dat tu dong Python 3.12 qua Windows winget...
        winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
        echo.
        echo Neu Python vua duoc cai xong, hay dong cua so nay va mo lai Chay_Windows.bat!
        pause
        exit /b 1
    ) else (
        echo Vui long tai va cai Python 3.12 tu: https://www.python.org/downloads/
        echo LUU Y: Nho tick o "Add python.exe to PATH" khi cai dat!
        start "" "https://www.python.org/downloads/"
        pause
        exit /b 1
    )
)

%PY_CMD% "%~dp0launch_studio.py" %*
set "EXIT_CODE=%ERRORLEVEL%"

if not "%EXIT_CODE%"=="0" (
    echo.
    echo [Loi] Khoi chay that bai (ma loi %EXIT_CODE%). Xem thong bao phia tren.
    pause
)

exit /b %EXIT_CODE%
