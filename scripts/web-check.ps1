# 웹 타입/컴파일 검사 (cargo check)
# 사용법: npm run typecheck  또는  powershell -ExecutionPolicy Bypass -File scripts/web-check.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot "web-env.ps1")

if (-not (Enable-WebToolchain)) { exit 1 }

Push-Location (Join-Path $root "apps\web")
try {
    cargo check --all-targets
}
finally {
    Pop-Location
}
