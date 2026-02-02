@echo off
REM Quick launcher for RPLiDAR Viewer

echo Starting RPLiDAR Viewer...
python lidar_viewer.py

if %errorlevel% neq 0 (
    echo.
    echo ERROR: Failed to run the application!
    echo.
    echo Make sure you have installed the dependencies:
    echo   install.bat
    echo.
    pause
)
