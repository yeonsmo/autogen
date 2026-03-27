# PDF-to-Excel Converter - Windows Setup Script
# PowerShell에서 실행: .\setup.ps1

$ErrorActionPreference = "Stop"
$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  PDF-to-Excel Converter - Setup" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# 1. Check Python
Write-Host "[1/5] Python 확인 중..." -ForegroundColor Yellow
$pythonCmd = $null
foreach ($cmd in @("python", "python3", "py")) {
    try {
        $ver = & $cmd --version 2>&1
        if ($ver -match "Python 3\.(\d+)") {
            $minor = [int]$Matches[1]
            if ($minor -ge 10) {
                $pythonCmd = $cmd
                Write-Host "  Python 발견: $ver" -ForegroundColor Green
                break
            }
        }
    } catch {}
}

if (-not $pythonCmd) {
    Write-Host "  ERROR: Python 3.10 이상이 필요합니다." -ForegroundColor Red
    Write-Host "  https://www.python.org/downloads/ 에서 설치해주세요." -ForegroundColor Red
    exit 1
}

# 2. Create virtual environment
Write-Host "[2/5] 가상환경 생성 중..." -ForegroundColor Yellow
$venvPath = Join-Path $ProjectDir ".venv"
if (-not (Test-Path $venvPath)) {
    & $pythonCmd -m venv $venvPath
    Write-Host "  가상환경 생성 완료" -ForegroundColor Green
} else {
    Write-Host "  가상환경 이미 존재" -ForegroundColor Green
}

# 3. Activate and install Python dependencies
Write-Host "[3/5] Python 패키지 설치 중..." -ForegroundColor Yellow
$pipPath = Join-Path $venvPath "Scripts\pip.exe"
$requirementsPath = Join-Path $ProjectDir "requirements.txt"
& $pipPath install -r $requirementsPath --quiet
Write-Host "  Python 패키지 설치 완료" -ForegroundColor Green

# 4. Check Tesseract OCR
Write-Host "[4/5] Tesseract OCR 확인 중..." -ForegroundColor Yellow
$tesseractPaths = @(
    "C:\Program Files\Tesseract-OCR\tesseract.exe",
    "C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"
)
$tesseractFound = $false
foreach ($tp in $tesseractPaths) {
    if (Test-Path $tp) {
        $tesseractFound = $true
        Write-Host "  Tesseract 발견: $tp" -ForegroundColor Green
        break
    }
}
# Also check PATH
if (-not $tesseractFound) {
    try {
        $tver = & tesseract --version 2>&1
        if ($tver) {
            $tesseractFound = $true
            Write-Host "  Tesseract 발견 (PATH)" -ForegroundColor Green
        }
    } catch {}
}

if (-not $tesseractFound) {
    Write-Host "  WARNING: Tesseract OCR가 설치되지 않았습니다." -ForegroundColor DarkYellow
    Write-Host "  스캔된 PDF의 OCR 기능을 사용하려면 Tesseract를 설치해주세요:" -ForegroundColor DarkYellow
    Write-Host "  https://github.com/UB-Mannheim/tesseract/wiki" -ForegroundColor DarkYellow
    Write-Host "  (한국어 지원: 설치 시 'Korean' 언어팩 선택)" -ForegroundColor DarkYellow
    Write-Host ""
    Write-Host "  Tesseract 없이도 텍스트 기반 PDF 변환은 정상 작동합니다." -ForegroundColor DarkYellow
}

# 5. Done
Write-Host ""
Write-Host "[5/5] 설치 완료!" -ForegroundColor Green
Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  실행 방법: .\run.ps1" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
