$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
Write-Host "Building Stellar Frontier for Windows..." -ForegroundColor Cyan

$addBin = @()
foreach ($dll in @("prism.dll", "Tolk.dll", "nvdaControllerClient64.dll")) {
    if (Test-Path $dll) {
        $addBin += "--add-binary"
        $addBin += "$dll;."
    }
}

python -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name "Stellar_Frontier" `
    @addBin `
    main.py

Write-Host "Build complete: dist\Stellar_Frontier.exe" -ForegroundColor Green
