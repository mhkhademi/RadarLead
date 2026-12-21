@echo off
title Radar Lead
echo ============================================
echo   Starting Radar Lead (Backend + Web UI)
echo ============================================
echo.
if exist "backend\.venv\Scripts\python.exe" (
  start "Radar Lead Server" cmd /k "cd backend && .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
  timeout /t 2 >nul
  start http://127.0.0.1:8000
  echo Opened http://127.0.0.1:8000 in your browser!
) else (
  echo Backend virtualenv not found. Please run pip install first.
)
pause
