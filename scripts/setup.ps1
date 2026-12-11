# 개발 환경 초기화 스크립트 (Windows / PowerShell 5.1+)
# 사용법: npm run setup
#         또는 powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
#         Rust/MinGW 자동 설치:  ... -InstallToolchain
param(
    [switch]$SkipWeb,
    [switch]$SkipApi,
    [switch]$InstallToolchain
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
. (Join-Path $PSScriptRoot "web-env.ps1")

Write-Host "== visa-labor-app 개발 환경 설정 ==" -ForegroundColor Cyan

$node = Get-Command node -ErrorAction SilentlyContinue
$npm = Get-Command npm -ErrorAction SilentlyContinue
$python = Get-Command python -ErrorAction SilentlyContinue

if (-not $npm) {
    Write-Warning "npm을 찾을 수 없습니다. npm 없이도 scripts/*.ps1을 직접 실행할 수 있습니다."
}
if (-not $python) {
    Write-Warning "Python을 찾을 수 없습니다. https://www.python.org/downloads/ 에서 3.11 이상을 설치한 뒤 다시 실행하세요."
}

if ($python) {
    $version = & python -c "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Microsoft Store의 Python 별칭만 감지되었습니다. 실제 Python 3.11+를 설치하고 PATH를 확인하세요."
    }
    else {
        Write-Host "Python $version 감지" -ForegroundColor DarkGray
    }
}

if (-not $SkipWeb) {
    Write-Host "[1/3] 웹(Rust + Axum) 툴체인 확인" -ForegroundColor Yellow

    if (-not (Enable-WebToolchain)) {
        if ($InstallToolchain) {
            Write-Host "  Rust/MinGW를 사용자 폴더에 설치합니다." -ForegroundColor DarkGray
            & (Join-Path $PSScriptRoot "install-rust.ps1")
            if (-not (Enable-WebToolchain)) {
                throw "툴체인 설치 후에도 cargo를 찾지 못했습니다. 새 터미널에서 다시 실행하세요."
            }
        }
        else {
            Write-Warning "Rust/MinGW가 없어 웹 검사를 건너뜁니다. -InstallToolchain 을 붙여 다시 실행하세요."
        }
    }

    if (Get-Command cargo -ErrorAction SilentlyContinue) {
        Push-Location (Join-Path $root "apps\web")
        try {
            cargo check
        }
        finally {
            Pop-Location
        }
    }
}

if (-not $SkipApi -and $python) {
    Write-Host "[2/3] 백엔드 가상환경 생성 (apps/api/.venv)" -ForegroundColor Yellow
    if (-not (Test-Path "apps/api/.venv")) {
        python -m venv "apps/api/.venv"
    }
    $venvPython = Join-Path $root "apps/api/.venv/Scripts/python.exe"
    & $venvPython -m pip install --upgrade pip
    & $venvPython -m pip install -e "apps/api[dev]"

    if (-not (Test-Path "apps/api/.env")) {
        Copy-Item "apps/api/.env.example" "apps/api/.env"
        Write-Host "  apps/api/.env 생성" -ForegroundColor DarkGray
    }
}
elseif (-not $SkipApi) {
    Write-Warning "Python이 없어 백엔드 설치를 건너뜁니다."
}

Write-Host "[3/3] 완료" -ForegroundColor Green
Write-Host ""
Write-Host "다음 단계:" -ForegroundColor Cyan
Write-Host "  npm run dev        # API(8000) + 웹(3000) 동시 실행"
Write-Host "  npm run dev:web    # Rust 웹만 실행"
Write-Host "  npm run dev:api    # FastAPI만 실행"
Write-Host "  npm run test:api   # 백엔드 테스트"
Write-Host ""
Write-Host "API 문서: http://127.0.0.1:8000/docs"
Write-Host "웹 앱  : http://127.0.0.1:3000"
