$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Python = Join-Path $Root '.venv\Scripts\python.exe'
$Runtime = Join-Path $Root 'storage\runtime'
$PidFile = Join-Path $Runtime 'server.json'
$Port = 8791
if ($env:RESILIX_PORT) { $Port = [int]$env:RESILIX_PORT }
$Url = "http://127.0.0.1:$Port"
$env:RESILIX_PORT = "$Port"
function Ready {
    try { $r = Invoke-RestMethod "$Url/api/health" -TimeoutSec 6; return ($r.version -eq '1.0.0' -and $r.status -eq 'online') } catch { return $false }
}
try {
    if (!(Test-Path $Python) -or !(Test-Path 'web\index.html')) { throw 'Run setup.bat first.' }
    New-Item -ItemType Directory -Force $Runtime | Out-Null
    if (Test-Path $PidFile) {
        $Saved = Get-Content $PidFile -Raw | ConvertFrom-Json
        $Old = Get-Process -Id $Saved.pid -ErrorAction SilentlyContinue
        if ($Old -and $Old.StartTime.ToUniversalTime().Ticks.ToString() -eq $Saved.ticks) {
            $Url = "http://127.0.0.1:$($Saved.port)"
            if (Ready) { Start-Process $Url; exit 0 }
            throw 'Recorded server is not ready. Run stop.bat and retry.'
        }
    }
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback,$Port)
    try { $listener.Start() } catch { throw "Port $Port is busy. Set RESILIX_PORT to another port." } finally { $listener.Stop() }
    $Out = Join-Path $Runtime 'server.log'
    $Err = Join-Path $Runtime 'server-error.log'
    $Proc = Start-Process -FilePath $Python -ArgumentList @('-m','backend.server') -WorkingDirectory $Root -RedirectStandardOutput $Out -RedirectStandardError $Err -WindowStyle Hidden -PassThru
    @{pid=$Proc.Id;ticks=$Proc.StartTime.ToUniversalTime().Ticks.ToString();port=$Port} | ConvertTo-Json | Set-Content $PidFile
    $Deadline = (Get-Date).AddSeconds(60)
    while ((Get-Date) -lt $Deadline) {
        if (Ready) { Start-Process $Url; Write-Host "ResiliX ready at $Url" -ForegroundColor Green; exit 0 }
        if ($Proc.HasExited) { throw "Server exited. See $Err" }
        Start-Sleep -Seconds 1
    }
    throw "Server not ready. See $Err"
} catch { Write-Host $_ -ForegroundColor Red; exit 1 }
