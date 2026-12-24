@echo off
cd /d "%~dp0"
set "PY=python"
if exist "D:\Program\anaconda3\python.exe" set "PY=D:\Program\anaconda3\python.exe"
"%PY%" -B app.py
if errorlevel 1 pause
