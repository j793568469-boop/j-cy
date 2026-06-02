@echo off
chcp 65001 >nul
title Company Hub Agent

REM Check if config exists
if not exist "%~dp0agent_config.json" (
    echo First run - configuring...
    python "%~dp0setup.py"
    echo.
)

echo Starting Company Hub Agent...
echo Close this window to stop.
echo.
"%~dp0agent.exe"
pause
