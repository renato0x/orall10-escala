@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Preparando ambiente local pela primeira vez...
    python -m venv .venv
    if errorlevel 1 (
        echo Erro: Python nao encontrado no sistema.
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" run.py
) else (
    ".venv\Scripts\python.exe" run.py
    if errorlevel 1 pause
)
