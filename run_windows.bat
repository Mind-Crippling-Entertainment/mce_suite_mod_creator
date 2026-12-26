@echo off
setlocal
cd /d "%~dp0"
python mod_creator.py %*
if errorlevel 1 pause
