@echo off
chcp 65001 >nul
set PYTHONUTF8=1
.venv\Scripts\python -m jarvis %*
pause
