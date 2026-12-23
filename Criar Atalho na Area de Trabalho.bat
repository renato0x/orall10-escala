@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Preparando ambiente local antes de criar o atalho...
    python -m venv .venv
    if errorlevel 1 (
        echo Erro: Python nao encontrado no sistema.
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

powershell -NoProfile -ExecutionPolicy Bypass -Command "$dir = (Get-Location).Path; $ws = New-Object -ComObject WScript.Shell; $desktop = [Environment]::GetFolderPath('Desktop'); $lnk = $ws.CreateShortcut((Join-Path $desktop 'Escala de Auxiliares.lnk')); $lnk.TargetPath = 'wscript.exe'; $lnk.Arguments = '\"' + (Join-Path $dir 'iniciar.vbs') + '\"'; $lnk.WorkingDirectory = $dir; $lnk.IconLocation = (Join-Path $dir 'static\orall10.ico'); $lnk.Description = 'Escala de Auxiliares - Orall10'; $lnk.Save()"

if errorlevel 1 (
    echo Nao foi possivel criar o atalho automaticamente.
    pause
    exit /b 1
)

echo Atalho "Escala de Auxiliares" criado na Area de Trabalho!
timeout /t 3 >nul
