$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$apiDir = Join-Path $root "apps/api"
$python = Join-Path $apiDir ".venv/Scripts/python.exe"

if (-not (Test-Path $python)) {
    Write-Host "가상환경이 없습니다. 먼저 'npm run setup'을 실행하세요." -ForegroundColor Red
    exit 1
}

if (-not (Test-Path (Join-Path $apiDir ".env"))) {
    Copy-Item (Join-Path $apiDir ".env.example") (Join-Path $apiDir ".env")
    Write-Host "apps/api/.env 파일을 생성했습니다." -ForegroundColor DarkGray
}

Push-Location $apiDir
try {
    & $python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
}
finally {
    Pop-Location
}
