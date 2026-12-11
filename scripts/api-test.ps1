$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$apiDir = Join-Path $root "apps/api"
$python = Join-Path $apiDir ".venv/Scripts/python.exe"

if (-not (Test-Path $python)) {
    Write-Host "가상환경이 없습니다. 먼저 'npm run setup'을 실행하세요." -ForegroundColor Red
    exit 1
}

Push-Location $apiDir
try {
    & $python -m pytest -q
}
finally {
    Pop-Location
}
