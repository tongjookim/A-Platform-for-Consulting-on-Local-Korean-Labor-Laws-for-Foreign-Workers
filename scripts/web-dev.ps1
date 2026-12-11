# 웹 개발 서버 실행 (Axum + Askama SSR)
# 사용법: npm run dev:web  또는  powershell -ExecutionPolicy Bypass -File scripts/web-dev.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot "web-env.ps1")

if (-not (Enable-WebToolchain)) { exit 1 }

if (-not $env:API_BASE_URL) { $env:API_BASE_URL = "http://127.0.0.1:8000" }
if (-not $env:WEB_PORT) { $env:WEB_PORT = "3000" }
if (-not $env:WEB_BIND) { $env:WEB_BIND = "127.0.0.1" }
if (-not $env:RUST_LOG) { $env:RUST_LOG = "info" }

Write-Host "웹 서버 http://$($env:WEB_BIND):$($env:WEB_PORT) (API: $($env:API_BASE_URL))" -ForegroundColor DarkGray

Push-Location (Join-Path $root "apps\web")
try {
    cargo run
}
finally {
    Pop-Location
}
