$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$env:PYINSTALLER_CONFIG_DIR = Join-Path $PSScriptRoot "build\pyinstaller"
& $python -m PyInstaller --windowed --onefile --name Tide-0.1.0-alpha.3 --icon assets/arrow-a-48.png --add-data "assets:assets" --exclude-module PySide6.QtNetwork --exclude-module PySide6.QtQml --exclude-module PySide6.QtQuick --noupx app.py
if ($LASTEXITCODE -ne 0) {throw 'Build failed'}
