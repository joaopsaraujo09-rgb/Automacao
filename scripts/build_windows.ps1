$ErrorActionPreference = "Stop"

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Error "Ambiente virtual nao encontrado. Execute primeiro: powershell -ExecutionPolicy Bypass -File .\scripts\install_windows.ps1"
}

$Python = ".\.venv\Scripts\python.exe"

Write-Host "Instalando dependencias de build..."
& $Python -m pip install -e .[build]

Write-Host "Limpando saidas anteriores..."
if (Test-Path ".\dist") {
    Remove-Item ".\dist" -Recurse -Force
}
if (Test-Path ".\build") {
    Remove-Item ".\build" -Recurse -Force
}

Write-Host "Gerando executavel Windows..."
& .\.venv\Scripts\pyinstaller.exe `
    --name "MAContabilAutomacao" `
    --windowed `
    --clean `
    --noconfirm `
    --collect-all PySide6 `
    --hidden-import googleapiclient.discovery `
    --hidden-import google_auth_oauthlib.flow `
    --hidden-import google.oauth2.credentials `
    --hidden-import google.auth.transport.requests `
    --hidden-import openpyxl `
    .\src\ma_contabil_automacao\__main__.py

Write-Host ""
Write-Host "Build concluido em: .\dist\MAContabilAutomacao"
Write-Host "Mantenha planilhas, credentials.json, config, logs e token fora do executavel."
