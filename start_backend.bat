@echo off
title Personal AI Assistant - Backend (FastAPI)
echo ========================================================
echo        Starting Personal AI Assistant Backend
echo        FastAPI Server: http://127.0.0.1:8000
echo        API Docs:       http://127.0.0.1:8000/docs
echo ========================================================
echo.
cd /d "%~dp0backend"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
pause
