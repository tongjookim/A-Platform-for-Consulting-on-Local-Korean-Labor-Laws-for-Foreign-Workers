# 웹 릴리스 빌드 (cargo build --release)
# 사용법: npm run build  또는  powershell -ExecutionPolicy Bypass -File scripts/web-build.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot "web-env.ps1")

if (-not (Enable-WebToolchain)) { exit 1 }

Push-Location (Join-Path $root "apps\web")
try {
    cargo build --release
    $exe = Join-Path $env:CARGO_TARGET_DIR "release\visa-labor-web.exe"
    Write-Host ""
    Write-Host "빌드 완료: $exe" -ForegroundColor Green
    Write-Host "실행: `$env:API_BASE_URL='http://127.0.0.1:8000'; & '$exe'" -ForegroundColor DarkGray
}
finally {
    Pop-Location
}
