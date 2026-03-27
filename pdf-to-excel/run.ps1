# PDF-to-Excel Converter - Run Script
# PowerShell에서 실행: .\run.ps1

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPython = Join-Path $ProjectDir ".venv\Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    Write-Host "가상환경이 없습니다. 먼저 .\setup.ps1 을 실행해주세요." -ForegroundColor Red
    exit 1
}

Write-Host "PDF-to-Excel Converter 시작 중..." -ForegroundColor Cyan
& $venvPython (Join-Path $ProjectDir "app.py")
