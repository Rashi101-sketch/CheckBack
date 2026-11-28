param(
    [ValidateSet('mock', 'live')]
    [string]$Mode = 'mock',
    [int]$Port = 8000
)

$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$backend = Join-Path $projectRoot 'backend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Install backend dependencies using the README before starting the demo.'
}

Push-Location (Join-Path $projectRoot 'frontend')
try {
    & npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
} finally {
    Pop-Location
}

$env:TELSTRA_MODE = $Mode
$env:PORT = [string]$Port
if (-not $env:CHECKBACK_DB) {
    $env:CHECKBACK_DB = Join-Path $env:TEMP "checkback-demo-$Port.db"
}
Write-Host "CheckBack is available at http://127.0.0.1:$Port/"
Push-Location $backend
try {
    & $python -m uvicorn app.main:app --host 127.0.0.1 --port $Port
    if ($LASTEXITCODE -ne 0) { throw 'CheckBack server stopped with an error.' }
} finally {
    Pop-Location
}
