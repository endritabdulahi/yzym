@echo off
setlocal
"%~dp0runtime\python\python.exe" "%~dp0robot-lab\launch.py" drone %*
if errorlevel 1 pause
