@echo off
cd /d "%~dp0"
title JARVIS setup
echo ===== JARVIS setup =====
echo.

REM --- find Python 3.11 or 3.12 (newer versions often lack packages)
set PY=
py -3.12 --version >nul 2>nul && set PY=py -3.12
if not defined PY py -3.11 --version >nul 2>nul && set PY=py -3.11
if not defined PY python --version >nul 2>nul && set PY=python
if not defined PY goto nopython
echo Using: %PY%
%PY% --version

REM --- ollama
where ollama >nul 2>nul
if errorlevel 1 goto noollama

REM --- virtual environment and packages
if not exist .venv\Scripts\python.exe (
  echo Creating the Python environment...
  %PY% -m venv .venv
  if errorlevel 1 goto fail
)
echo Installing packages, this can take a few minutes...
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
if errorlevel 1 goto pipfail

REM --- language model
echo.
echo Downloading the language model, about 5 GB, only the first time...
ollama pull qwen2.5:7b
if errorlevel 1 goto fail

echo.
echo ===== Setup finished. Now double-click run.bat =====
pause
exit /b 0

:nopython
echo Python was not found.
echo Install Python 3.12 from https://www.python.org/downloads/ and tick "Add python.exe to PATH", then run this file again.
pause
exit /b 1

:noollama
echo Ollama was not found.
echo Install it from https://ollama.com/download, open it once, then run this file again.
pause
exit /b 1

:pipfail
echo.
echo Installing the packages failed. The most common cause is a Python version that is too new.
echo Install Python 3.12 from python.org, delete the folder named .venv, and run this file again.
pause
exit /b 1

:fail
echo.
echo Something went wrong. Please send a screenshot of this window.
pause
exit /b 1
