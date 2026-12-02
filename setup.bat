@echo off
REM One-time setup for Windows. Needs Python 3.11 or 3.12 (python.org, tick "Add to PATH") and Ollama (ollama.com).
python -m venv .venv || (echo Python was not found. Install it from python.org & pause & exit /b 1)
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt || (echo Install failed. Please use Python 3.11 or 3.12. & pause & exit /b 1)
where ollama >nul 2>nul || (echo Ollama is not installed. Get it from https://ollama.com, install it, then run this file again. & pause & exit /b 1)
echo Downloading the language model (about 5 GB, one time)...
ollama pull qwen2.5:7b
echo.
echo Done. Double-click run.bat to start JARVIS. Everything runs on this PC.
pause
