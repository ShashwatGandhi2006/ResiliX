$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
try {
    Write-Host 'ResiliX | First-time setup' -ForegroundColor Cyan
    if (!(Test-Path '.venv\Scripts\python.exe')) {
        if (!(Get-Command py -ErrorAction SilentlyContinue)) { throw 'Install standard Python 3.11 with the Windows py launcher.' }
        $Versions = (& py -0p | Out-String)
        if ($Versions -match '3\.11\s') { & py -3.11 -m venv .venv }
        elseif ($Versions -match '3\.12\s') { & py -3.12 -m venv .venv }
        elseif ($Versions -match '3\.13\s') { & py -3.13 -m venv .venv }
        else { throw 'Install standard Python 3.11, 3.12 or 3.13 (not 3.13t).' }
        if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed.' }
    }
    $Python = Join-Path $Root '.venv\Scripts\python.exe'
    & $Python -c 'import sys; assert sys.version_info[:2] >= (3,11); print(sys.version)'
    if ($LASTEXITCODE -ne 0) { throw 'Use Python 3.11 or newer.' }
    & $Python -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw 'Core verification failed.' }
    Write-Host 'Setup passed. Double-click start.bat. No pip, npm or Docker needed for the core application.' -ForegroundColor Green
} catch { Write-Host $_ -ForegroundColor Red; exit 1 }
