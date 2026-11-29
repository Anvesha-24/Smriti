@echo off
cd /d "%~dp0"
where docker >nul 2>&1
if errorlevel 1 (
  echo Install Docker Desktop for Windows and start it, then run this file again.
  pause
  exit /b 1
)
docker info >nul 2>&1
if errorlevel 1 (
  echo Open Docker Desktop and wait until its engine is running, then run this file again.
  pause
  exit /b 1
)
echo When Uvicorn is running, open http://localhost:3000 in Chrome.
docker compose up --build
pause
