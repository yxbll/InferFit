param([string]$Python="python")
$ErrorActionPreference='Stop'
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
try {
    & $Python -X utf8 windows/portable.py
    if ($LASTEXITCODE -ne 0) { throw 'Portable build or self-test failed.' }
} finally {
    Pop-Location
}
