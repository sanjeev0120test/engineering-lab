<#
.SYNOPSIS
  Run Ansible commands using the repo's WSL virtualenv (UTF-8 Linux controller).

.PARAMETER Distro
  WSL distribution name as shown by: wsl -l -v (default: Ubuntu).

.EXAMPLE
  .\scripts\ansible-wsl.ps1 ansible --version
  .\scripts\ansible-wsl.ps1 -Distro Debian ansible-playbook playbooks/lab_health.yml
  .\scripts\ansible-wsl.ps1 ansible-lint playbooks/
#>
[CmdletBinding(PositionalBinding = $false)]
param(
  [Parameter()]
  [string]$Distro = "Ubuntu",
  [Parameter(ValueFromRemainingArguments = $true)]
  [string[]]$CommandArgs
)

$ErrorActionPreference = "Stop"
$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$winPath = $repoRoot.Path

function ConvertTo-BashSingleQuoted {
  param([Parameter(Mandatory = $true)][string]$Value)
  return "'" + ($Value -replace "'", "'\''") + "'"
}

if (-not (Get-Command wsl.exe -ErrorAction SilentlyContinue)) {
  Write-Error "wsl.exe was not found. Install WSL and an Ubuntu (or other Linux) distro first."
}

# wslpath via wsl.exe can mangle backslashes from PowerShell; convert explicitly.
if ($winPath -notmatch '^([A-Za-z]):\\(.*)$') {
  Write-Error "Expected a drive-letter path (e.g. C:\...), got: $winPath"
}
$drive = $Matches[1].ToLower()
$rest = $Matches[2].Replace('\', '/')
$wslPath = "/mnt/$drive/$rest"
$quotedRoot = ConvertTo-BashSingleQuoted $wslPath

$distros = & wsl.exe -l -q 2>$null
if ($LASTEXITCODE -ne 0) {
  Write-Error "Unable to list WSL distributions. Run 'wsl --status' and retry."
}
$normalized = @($distros | ForEach-Object { ($_ -replace "`0", "").Trim() } | Where-Object { $_ })
if ($normalized -notcontains $Distro) {
  Write-Error "WSL distro '$Distro' was not found. Available: $($normalized -join ', '). Pass -Distro <Name>."
}

$venvCheck = "test -f $quotedRoot/.venv-wsl/bin/activate"
& wsl.exe -d $Distro -e bash -lc $venvCheck
if ($LASTEXITCODE -ne 0) {
  Write-Error @"
Missing WSL virtualenv: $wslPath/.venv-wsl

From WSL at the repository root, run:
  bash scripts/setup.sh --wsl

Then re-run this script.
"@
}

$activate = "set -euo pipefail; cd $quotedRoot; source $quotedRoot/.venv-wsl/bin/activate; export ANSIBLE_CONFIG=$quotedRoot/ansible/ansible.cfg; export ANSIBLE_COLLECTIONS_PATH=$quotedRoot/.ansible/collections"
if (-not $CommandArgs -or $CommandArgs.Count -eq 0) {
  & wsl.exe -d $Distro -e bash -lc "$activate; exec bash -l"
  exit $LASTEXITCODE
}

$quotedArgs = foreach ($arg in $CommandArgs) {
  ConvertTo-BashSingleQuoted $arg
}
$cmdLine = $quotedArgs -join " "
& wsl.exe -d $Distro -e bash -lc "$activate; $cmdLine"
exit $LASTEXITCODE
