@echo off
title Personal AI Assistant Launcher
echo ========================================================
echo        Starting Personal AI Assistant (Full Stack)
echo ========================================================
echo.
start "Personal AI Backend" cmd /c "%~dp0start_backend.bat"
start "Personal AI Frontend" cmd /c "%~dp0start_frontend.bat"
echo Services are launching:
echo  - Backend API & Docs: http://127.0.0.1:8000
echo  - Frontend React UI:  http://localhost:5173
echo.
