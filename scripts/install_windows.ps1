$ErrorActionPreference = "Stop"

function Get-BootstrapPython {
    $candidates = @(
        @{ Command = "py"; Args = @("-3.13") },
        @{ Command = "py"; Args = @("-3") },
        @{ Command = "python"; Args = @() }
    )

    foreach ($candidate in $candidates) {
        try {
            & $candidate.Command @($candidate.Args) --version *> $null
            if ($LASTEXITCODE -eq 0) {
                return $candidate
            }
        }
        catch {
        }
    }

    throw @"
Python nao encontrado.

Instale o Python 3.13 ou superior em:
https://www.python.org/downloads/windows/

Durante a instalacao, marque a opcao:
Add python.exe to PATH

Depois feche e abra o PowerShell novamente e rode:
powershell -ExecutionPolicy Bypass -File .\scripts\install_windows.ps1
"@
}

$Python = Get-BootstrapPython

Write-Host "Criando ambiente virtual..."
& $Python.Command @($Python.Args) -m venv .venv

$VenvPython = ".\.venv\Scripts\python.exe"

Write-Host "Atualizando pip..."
& $VenvPython -m pip install --upgrade pip

Write-Host "Instalando aplicacao e dependencias..."
& $VenvPython -m pip install -e .[dev]

Write-Host ""
Write-Host "Instalacao concluida."
Write-Host "Para abrir o sistema, execute:"
Write-Host "powershell -ExecutionPolicy Bypass -File .\scripts\run_windows.ps1"
