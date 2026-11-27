@echo off
title StegoChain Platform Launcher
cd /d "%~dp0"
echo ==========================================================
echo        STEGOCHAIN SECURE PLATFORM LAUNCHER
echo ==========================================================
python run_demo.py
if %ERRORLEVEL% NEQ 0 (
    echo Error launching StegoChain. Please ensure Python is installed.
    pause
)
