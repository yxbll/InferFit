$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Push-Location -LiteralPath $root
try {
    $name = python -X utf8 -c "from build import NAME; print(NAME)"
    if ($LASTEXITCODE -ne 0) { throw 'Python failed to resolve the runtime path' }
    $runtime = Join-Path (Join-Path $root 'dist') $name
    $program = Join-Path $runtime 'InferFit-Auto.pyz'
    foreach ($item in @('InferFit.cmd','Studio.cmd','Local.cmd','CPU.cmd','Run.cmd','Memory.cmd','Tune.cmd','Experts.cmd','profile.example.json','README.en.txt','README.zh-CN.txt','docs/en/README.md','docs/zh-CN/README.md')) {
        if (-not (Test-Path -LiteralPath (Join-Path $runtime $item) -PathType Leaf)) { throw "Missing $item" }
    }
    foreach ($mode in @('models','monitor','desktop','local','remote','cpu','memory','tune','experts')) {
        python -X utf8 $program $mode --help | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "CLI check failed for $mode" }
    }
    python -X utf8 -m unittest tests.test_layout tests.test_profiles tests.test_native tests.test_cpu tests.test_studio tests.test_studio_ui tests.test_password tests.test_custom
    if ($LASTEXITCODE -ne 0) { throw 'Offline checks failed' }
    Write-Output "Windows client smoke test passed for $name"
} finally {
    Pop-Location
}
