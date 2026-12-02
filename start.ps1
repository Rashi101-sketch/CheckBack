param(
    # Run a provider's own alarm fleet (CSV, see examples/fleet-example.csv): operations mode, real time,
    # nothing simulated. Leave it out to run the built-in demo story (a synthetic fleet in Footscray).
    [string]$Fleet = '',
    # Telstra APIs: 'recorded' replays real sandbox answers (works offline); 'live' calls the TDev sandbox
    # now (needs TELSTRA_CLIENT_ID / TELSTRA_CLIENT_SECRET in backend\.env).
    [ValidateSet('recorded', 'live')]
    [string]$Telstra = 'recorded',
    [int]$Port = 8000,
    # Let phones on the same Wi-Fi open the pendant and family pages (QR codes in the console)
    [switch]$Phones,
    # Skip the frontend build when nothing in frontend/ changed
    [switch]$NoBuild,
    # Optional development reloader. Keep off for a stable presentation process on Windows.
    [switch]$Reload
)

$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$backend = Join-Path $projectRoot 'backend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if (-not $pythonCommand) { throw 'Install Python and the backend dependencies first (README: "Install").' }
    $python = $pythonCommand.Source
    & $python -c 'import fastapi, uvicorn, httpx, pydantic'
    if ($LASTEXITCODE -ne 0) { throw 'Install the backend dependencies with python -m pip install -r backend/requirements.txt.' }
}

if ($Fleet) {
    $Fleet = (Resolve-Path -LiteralPath $Fleet).Path
    $env:CHECKBACK_FLEET = $Fleet
} else {
    Remove-Item Env:CHECKBACK_FLEET -ErrorAction SilentlyContinue
}

if (-not $NoBuild) {
    Push-Location (Join-Path $projectRoot 'frontend')
    try {
        if (-not (Test-Path -LiteralPath 'node_modules/vite/bin/vite.js') -or
            -not (Test-Path -LiteralPath 'node_modules/typescript/bin/tsc')) {
            & npm.cmd ci --no-audit --no-fund
            if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
        }
        & npm.cmd run build
        if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
    } finally {
        Pop-Location
    }
}

$env:TELSTRA_MODE = if ($Telstra -eq 'live') { 'live' } else { 'mock' }
$env:PORT = [string]$Port
if (-not $env:CHECKBACK_DB) {
    $env:CHECKBACK_DB = Join-Path $env:TEMP "checkback-$Port.db"
}

$bind = '127.0.0.1'
if ($Phones) {
    # Reachable from the local network only while this window is open. Windows may ask once whether
    # Python may accept connections on private networks: allow it.
    $bind = '0.0.0.0'
    $ip = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object { $_.IPAddress -notmatch '^(127\.|169\.254\.)' -and $_.PrefixOrigin -ne 'WellKnown' } |
        Select-Object -First 1).IPAddress
    if ($ip) { Write-Host "Phones on the same Wi-Fi: http://${ip}:$Port/  (use More > Connect demo phones for QR codes)" }
}

$what = if ($Fleet) { "operations mode, fleet: $(Split-Path -Leaf $Fleet)" } else { 'demo story' }
Write-Host "CheckBack ($what; Telstra: $Telstra) is starting at http://127.0.0.1:$Port/"
Write-Host "  Console: http://127.0.0.1:$Port/console   Story: http://127.0.0.1:$Port/story   API docs: http://127.0.0.1:$Port/api/docs"
Push-Location $backend
try {
    $serverArguments = @('-m', 'uvicorn', 'app.main:app', '--host', $bind, '--port', [string]$Port)
    if (-not $Fleet -and $Reload) {
        $serverArguments += @('--reload', '--reload-dir', (Join-Path $backend 'app'))
    }
    & $python @serverArguments
    if ($LASTEXITCODE -ne 0) { throw 'CheckBack server stopped with an error.' }
} finally {
    Pop-Location
}
