@echo off
cd /d "%~dp0"
title JARVIS
chcp 65001 >nul
set PYTHONUTF8=1
echo ===== JARVIS =====

if not exist .venv\Scripts\python.exe (
  echo JARVIS is not set up yet. Running setup first...
  echo.
  call setup.bat
  if not exist .venv\Scripts\python.exe goto end
)

REM --- make sure Ollama is running, start it if not
where ollama >nul 2>nul
if errorlevel 1 (
  echo Ollama is not installed. Get it from https://ollama.com/download and run setup.bat.
  goto end
)
ollama list >nul 2>nul
if errorlevel 1 (
  echo Starting Ollama...
  start "" /min ollama serve
  timeout /t 6 /nobreak >nul
)

.venv\Scripts\python -m jarvis %*
if errorlevel 1 echo. & echo JARVIS stopped with a problem. Please send a screenshot of this window.

:end
echo.
pause
