$ErrorActionPreference = "Stop"

if (Test-Path ".\.venv\Scripts\python.exe") {
    $Python = ".\.venv\Scripts\python.exe"
}
else {
    $Python = "python"
}

$env:PYTHONPATH = "src"
& $Python -m ma_contabil_automacao.tools.diagnose
