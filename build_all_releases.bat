@echo off
setlocal
cd /d "%~dp0"
echo ============================================================================
echo   MCE: The Suite — Mod Creator Multi-Platform Release Builder (Win + WSL + 7z)
echo ============================================================================
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build_all_releases.ps1" %*
pause
