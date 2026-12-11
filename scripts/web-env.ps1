# Rust/MinGW 사용자 범위 툴체인을 PATH 앞에 추가한다.
# web-dev.ps1 / web-build.ps1 / web-check.ps1 / setup.ps1 에서 dot-source 해서 사용한다.
function Enable-WebToolchain {
    $rustRoot = Join-Path $env:LOCALAPPDATA "Programs\rust"
    $cargoBin = Join-Path $rustRoot "cargo\bin"
    $mingwBin = Join-Path $env:LOCALAPPDATA "Programs\mingw64\bin"

    if (Test-Path (Join-Path $cargoBin "cargo.exe")) {
        $env:RUSTUP_HOME = Join-Path $rustRoot "rustup"
        $env:CARGO_HOME = Join-Path $rustRoot "cargo"
    }

    $paths = @()
    if (Test-Path (Join-Path $cargoBin "cargo.exe")) { $paths += $cargoBin }
    if (Test-Path (Join-Path $mingwBin "as.exe")) { $paths += $mingwBin }

    $current = ($env:PATH -split ";") | Where-Object { $_ }
    foreach ($path in $paths) {
        if ($current -notcontains $path) { $env:PATH = "$path;$env:PATH" }
    }

    if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
        Write-Host "Rust(cargo)를 찾을 수 없습니다." -ForegroundColor Red
        Write-Host "  powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install-rust.ps1" -ForegroundColor Yellow
        return $false
    }

    if (-not (Get-Command as.exe -ErrorAction SilentlyContinue)) {
        Write-Host "MinGW-w64 링커 도구(as.exe)를 찾을 수 없습니다." -ForegroundColor Red
        Write-Host "  powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install-rust.ps1" -ForegroundColor Yellow
        return $false
    }

    # OneDrive 동기화 폴더 안에서 빌드하면 느려지므로, 로컬 임시 폴더를 기본으로 쓴다.
    if (-not $env:CARGO_TARGET_DIR) {
        $env:CARGO_TARGET_DIR = Join-Path $env:LOCALAPPDATA "visa-labor-app\cargo-target"
    }

    return $true
}
