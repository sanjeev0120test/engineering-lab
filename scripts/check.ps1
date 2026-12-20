<#
.SYNOPSIS
  Local quality gate for Windows: lint, tests, and repository validation.
#>
$ErrorActionPreference = "Stop"
$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $repoRoot

$python = Join-Path $repoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
  $python = "python"
}

& $python -m ruff check src tests
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $python -m pytest
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $python -m engineering_lab validate --root $repoRoot
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if (Get-Command actionlint -ErrorAction SilentlyContinue) {
  actionlint
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host "check.ps1 passed"
