@echo off
title Personal AI Assistant
echo ========================================================
echo        Starting Personal AI Assistant Backend
echo ========================================================
echo.
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
pause
