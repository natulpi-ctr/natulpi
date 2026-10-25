@echo off
cd /d "%~dp0"
python -m jamak --demo
if errorlevel 1 pause
