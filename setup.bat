@echo off
REM One-time setup for Windows. Needs Python 3.11 or 3.12 (python.org, tick "Add to PATH").
python -m venv .venv || (echo Python was not found. Install it from python.org & pause & exit /b 1)
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt || (echo Install failed. Please use Python 3.11 or 3.12. & pause & exit /b 1)
if not exist .env copy .env.example .env
echo.
echo Done. Open the file named .env (in this folder) with Notepad, paste your Anthropic key after ANTHROPIC_API_KEY= and save.
echo Make sure it is saved as ".env" and not ".env.txt". Then double-click run.bat.
pause
