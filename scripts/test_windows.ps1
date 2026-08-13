$ErrorActionPreference = "Stop"

if (Test-Path ".\.venv\Scripts\python.exe") {
    $Python = ".\.venv\Scripts\python.exe"
}
else {
    $Python = "python"
}

$env:PYTHONPATH = "src"
& $Python -m unittest discover -s tests -v
& $Python -m compileall -q src tests
