@echo off
setlocal
"%~dp0runtime\python\python.exe" "%~dp0robot-lab\launch.py" maze %*
if errorlevel 1 pause
