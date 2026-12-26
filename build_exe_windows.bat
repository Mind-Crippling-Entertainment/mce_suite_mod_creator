@echo off
setlocal
cd /d "%~dp0"

echo ============================================================================
echo   MCE: The Suite — Mod Creator Standalone Windows (.exe) Builder
echo   Packages mod_creator.py into a single-file .exe (no Python needed to run)
echo ============================================================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3 is required to compile the .exe.
    echo Download Python 3 from https://www.python.org/downloads/ and check "Add Python to PATH".
    pause
    exit /b 1
)

if not exist ".build_venv\Scripts\python.exe" (
    echo [1/3] Creating temporary build virtual environment...
    python -m venv .build_venv
    if errorlevel 1 exit /b 1
)

echo [2/3] Installing / updating PyInstaller...
.build_venv\Scripts\python.exe -m pip install --upgrade pip pyinstaller
if errorlevel 1 exit /b 1

echo [3/3] Compiling standalone MCE-TheSuite-ModCreator.exe...
.build_venv\Scripts\python.exe -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --windowed ^
    --noupx ^
    --name "MCE-TheSuite-ModCreator" ^
    --hidden-import "mce_mod_core" ^
    mod_creator.py
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed.
    pause
    exit /b 1
)

copy /y LICENSE dist\LICENSE.txt >nul
copy /y README.md dist\README.md >nul

echo.
echo ============================================================================
echo   SUCCESS! Standalone executable created at:
echo     %CD%\dist\MCE-TheSuite-ModCreator.exe
echo   Users can run this .exe on Windows without installing Python!
echo ============================================================================
pause
