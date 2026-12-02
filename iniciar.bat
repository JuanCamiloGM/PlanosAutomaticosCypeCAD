@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist venv (echo Primero ejecute instalar.bat & pause & exit /b 1)
call venv\Scripts\activate.bat
set PYTHONPATH=%~dp0backend
python -m planos
