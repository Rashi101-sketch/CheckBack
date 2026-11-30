param(
    # mock = replay the recorded Telstra sandbox answers (works offline); live = call the sandbox now
    [ValidateSet('mock', 'live')]
    [string]$Mode = 'mock',
    [int]$Port = 8000,
    # Let phones on the same Wi-Fi open the pendant and family pages (QR codes in the console)
    [switch]$Phones,
    # Skip the frontend build when nothing in frontend/ changed
    [switch]$NoBuild
)

$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$backend = Join-Path $projectRoot 'backend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Install backend dependencies using the README before starting the demo.'
}

if (-not $NoBuild) {
    Push-Location (Join-Path $projectRoot 'frontend')
    try {
        & npm.cmd run build
        if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
    } finally {
        Pop-Location
    }
}

$env:TELSTRA_MODE = $Mode
$env:PORT = [string]$Port
if (-not $env:CHECKBACK_DB) {
    $env:CHECKBACK_DB = Join-Path $env:TEMP "checkback-demo-$Port.db"
}

$bind = '127.0.0.1'
if ($Phones) {
    # Reachable from the local network only while this window is open. Windows may ask once whether
    # Python may accept connections on private networks: allow it for the demo.
    $bind = '0.0.0.0'
    $ip = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object { $_.IPAddress -notmatch '^(127\.|169\.254\.)' -and $_.PrefixOrigin -ne 'WellKnown' } |
        Select-Object -First 1).IPAddress
    if ($ip) { Write-Host "Phones on the same Wi-Fi: http://${ip}:$Port/  (use the console's Phones button for QR codes)" }
}

Write-Host "CheckBack ($Mode) is starting at http://127.0.0.1:$Port/  ·  judge mode: http://127.0.0.1:$Port/judge"
Push-Location $backend
try {
    & $python -m uvicorn app.main:app --host $bind --port $Port
    if ($LASTEXITCODE -ne 0) { throw 'CheckBack server stopped with an error.' }
} finally {
    Pop-Location
}
