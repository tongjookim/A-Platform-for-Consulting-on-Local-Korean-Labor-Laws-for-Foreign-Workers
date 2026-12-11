# 관리자 권한 없이 Rust(gnu) + MinGW-w64를 사용자 폴더에 설치한다.
# 사용법: powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install-rust.ps1
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = "SilentlyContinue"

$rustRoot = Join-Path $env:LOCALAPPDATA "Programs\rust"
$cargoHome = Join-Path $rustRoot "cargo"
$rustupHome = Join-Path $rustRoot "rustup"
$mingwRoot = Join-Path $env:LOCALAPPDATA "Programs\mingw64"
$downloadDir = Join-Path $env:TEMP "visa-labor-toolchain"

New-Item -ItemType Directory -Force -Path $rustRoot, $downloadDir | Out-Null

Write-Host "== Rust(gnu) + MinGW-w64 설치 ==" -ForegroundColor Cyan
Write-Host "설치 위치: $rustRoot" -ForegroundColor DarkGray
Write-Host "           $mingwRoot" -ForegroundColor DarkGray

# 1) rustup
if (-not (Test-Path (Join-Path $cargoHome "bin\rustup.exe"))) {
    Write-Host "[1/3] rustup 다운로드" -ForegroundColor Yellow
    $init = Join-Path $downloadDir "rustup-init.exe"
    Invoke-WebRequest "https://static.rust-lang.org/rustup/dist/x86_64-pc-windows-gnu/rustup-init.exe" -OutFile $init -TimeoutSec 600

    $env:RUSTUP_HOME = $rustupHome
    $env:CARGO_HOME = $cargoHome
    & $init -y --no-modify-path --default-host x86_64-pc-windows-gnu --default-toolchain stable --profile minimal
}
else {
    Write-Host "[1/3] rustup 이미 설치됨" -ForegroundColor DarkGray
}

$env:RUSTUP_HOME = $rustupHome
$env:CARGO_HOME = $cargoHome
$cargo = Join-Path $cargoHome "bin\cargo.exe"
$rustup = Join-Path $cargoHome "bin\rustup.exe"

if (-not (Test-Path $cargo)) {
    throw "cargo 설치에 실패했습니다. $cargoHome\bin 을 확인하세요."
}

# 2) gnu 툴체인
Write-Host "[2/3] stable-x86_64-pc-windows-gnu 툴체인 확인" -ForegroundColor Yellow
& $rustup toolchain install stable-x86_64-pc-windows-gnu --profile minimal
& $rustup default stable-x86_64-pc-windows-gnu

# 3) MinGW-w64 (as.exe / dlltool.exe)
if (-not (Test-Path (Join-Path $mingwRoot "bin\as.exe"))) {
    Write-Host "[3/3] MinGW-w64(winlibs) 다운로드" -ForegroundColor Yellow
    $headers = @{ "User-Agent" = "visa-labor-app-setup" }
    $release = Invoke-RestMethod "https://api.github.com/repos/brechtsanders/winlibs_mingw/releases/latest" -Headers $headers -TimeoutSec 120
    $asset = $release.assets |
        Where-Object { $_.name -match '^winlibs-x86_64-posix-seh-gcc-.*mingw-w64ucrt.*\.zip$' -and $_.name -notmatch 'llvm' } |
        Select-Object -First 1

    if (-not $asset) {
        throw "MinGW-w64 배포 파일을 찾지 못했습니다. https://winlibs.com 에서 직접 설치하세요."
    }

    $zip = Join-Path $downloadDir $asset.name
    Write-Host "  $($asset.name) ($([math]::Round($asset.size / 1MB, 1)) MB)" -ForegroundColor DarkGray
    Invoke-WebRequest $asset.browser_download_url -OutFile $zip -TimeoutSec 1800

    $extract = Join-Path $downloadDir "mingw-extract"
    if (Test-Path $extract) { Remove-Item -Recurse -Force $extract }
    Expand-Archive -Path $zip -DestinationPath $extract -Force

    $inner = Get-ChildItem $extract -Directory | Where-Object { $_.Name -like "mingw64*" } | Select-Object -First 1
    if (-not $inner) { throw "압축 파일 구조를 해석하지 못했습니다: $zip" }

    New-Item -ItemType Directory -Force -Path $mingwRoot | Out-Null
    Copy-Item (Join-Path $inner.FullName "*") $mingwRoot -Recurse -Force
    Remove-Item -Recurse -Force $extract
}
else {
    Write-Host "[3/3] MinGW-w64 이미 설치됨" -ForegroundColor DarkGray
}

Write-Host ""
Write-Host "설치 완료" -ForegroundColor Green
& $cargo --version
& (Join-Path $mingwRoot "bin\gcc.exe") --version | Select-Object -First 1
Write-Host ""
Write-Host "다음 단계: npm run setup" -ForegroundColor Cyan
