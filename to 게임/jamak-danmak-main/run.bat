@echo off
cd /d "%~dp0"
python -m jamak
if errorlevel 1 pause
