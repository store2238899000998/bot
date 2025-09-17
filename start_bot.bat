@echo off
echo Starting MetaTrader 5 Trading Bot...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher
    pause
    exit /b 1
)

REM Check if config file exists
if not exist "config\trading_config.json" (
    echo ERROR: Configuration file not found
    echo Please run setup first: python scripts\setup.py
    pause
    exit /b 1
)

REM Start the bot
echo Starting bot in demo mode...
echo Press Ctrl+C to stop the bot
echo.
python main.py --demo

pause
