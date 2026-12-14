@echo off
setlocal
"%~dp0runtime\python\python.exe" "%~dp0robot-lab\launch.py" ring %*
if errorlevel 1 pause
