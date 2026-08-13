$ErrorActionPreference = "Stop"

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Error "Ambiente virtual nao encontrado. Execute primeiro: powershell -ExecutionPolicy Bypass -File .\scripts\install_windows.ps1"
}

& .\.venv\Scripts\python.exe -m ma_contabil_automacao
