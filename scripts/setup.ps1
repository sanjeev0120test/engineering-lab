<#
.SYNOPSIS
  Create the Windows Python virtualenv used for validation, lint, and tests.

.DESCRIPTION
  Ansible itself still runs in WSL. After this script, create the WSL venv with:
    wsl -d Ubuntu -- bash -lc "cd /mnt/c/dev/engineering-lab && bash scripts/setup.sh --wsl"
#>
$ErrorActionPreference = "Stop"
$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $repoRoot

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
  Write-Error "python was not found on PATH. Install Python 3.11+ and retry."
}

python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -e ".[dev]"
Write-Host "Windows validation environment ready: $repoRoot\.venv"
Write-Host "For Ansible on Windows, run scripts/setup.sh --wsl inside WSL."
