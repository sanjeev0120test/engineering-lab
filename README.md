# engineering-lab

Production-minded lab for local infrastructure automation. The repository ships a validated Ansible controller layout, an IAM policy sample, cross-platform helper scripts, and a fast CI gate.

[![ci](https://github.com/sanjeev0120test/engineering-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/sanjeev0120test/engineering-lab/actions/workflows/ci.yml)
[![gitleaks](https://github.com/sanjeev0120test/engineering-lab/actions/workflows/gitleaks.yml/badge.svg)](https://github.com/sanjeev0120test/engineering-lab/actions/workflows/gitleaks.yml)

## What this repository is

`engineering-lab` is a small, executable engineering system:

- A Python validator (`engineering-lab validate`) checks structure, IAM JSON, Ansible manifests, scripts, and CI timeouts.
- Ansible runs from a pinned virtualenv and a localhost playbook that proves the controller works.
- Windows uses WSL as the Ansible controller. macOS and Linux use a native virtualenv.
- GitHub Actions runs lint, tests, validation, shell checks, and Ansible syntax in parallel, each with a two-minute timeout.

## Architecture

```text
                 +---------------------------+
                 |  GitHub Actions           |
                 |  ci / gitleaks / scorecard|
                 +-------------+-------------+
                               |
                               v
 +-------------+     +---------+----------+     +------------------+
 | scripts/    | --> | engineering_lab    | --> | ansible/         |
 | setup/check |     | validate + doctor  |     | cfg, inventory,  |
 | OS helpers  |     | pytest + ruff      |     | lab_health.yml   |
 +-------------+     +---------+----------+     +------------------+
                               |
                               v
                     +---------+----------+
                     | iam/               |
                     | policy sample JSON |
                     +--------------------+
```

| Layer | Responsibility |
|-------|----------------|
| `src/engineering_lab` | Repository validation CLI and typed findings |
| `tests/` | Unit and CLI tests for the validator |
| `ansible/` | Controller config, localhost inventory, health playbook, Galaxy collections |
| `scripts/` | Setup, check, and OS-specific Ansible launchers |
| `iam/` | Sample AWS MCP IAM policy, validated as JSON |
| `.github/workflows/` | CI, secret scanning, SBOM, Scorecard, auto-merge |

## Repository layout

| Path | Purpose |
|------|---------|
| [`src/engineering_lab/`](src/engineering_lab/) | Validation package and CLI |
| [`tests/`](tests/) | Pytest suite |
| [`ansible/`](ansible/) | Ansible config, inventory, playbook, collections |
| [`scripts/`](scripts/) | Setup, check, and Ansible helpers |
| [`iam/aws-mcp-preview-policy.json`](iam/aws-mcp-preview-policy.json) | Sample IAM policy for AWS MCP preview |
| [`requirements-ansible.txt`](requirements-ansible.txt) | Ansible Core and ansible-lint pins |
| [`pyproject.toml`](pyproject.toml) | Package metadata, pytest, and Ruff config |

Virtualenvs are gitignored:

| OS | Path | Used by |
|----|------|---------|
| Windows / macOS / Linux validation | `.venv/` | `scripts/setup.ps1`, `scripts/check.ps1`, `scripts/check.sh` |
| macOS / Linux Ansible | `.venv/` | [`scripts/ansible-macos.sh`](scripts/ansible-macos.sh) |
| Windows Ansible (WSL) | `.venv-wsl/` | [`scripts/ansible-wsl.ps1`](scripts/ansible-wsl.ps1) |

## Prerequisites

| Tool | Role |
|------|------|
| Git | Version control |
| Python 3.11+ | Validator, tests, Ansible controller |
| WSL + Ubuntu | Ansible controller on Windows |
| [Gitleaks](https://github.com/gitleaks/gitleaks) | Optional local secret scan |

```bash
git --version
python --version
```

On Windows, `python` is the expected interpreter. On macOS and Linux, `python3` is used by the shell helpers.

## Quick start

```bash
git clone https://github.com/sanjeev0120test/engineering-lab.git
cd engineering-lab
```

### Windows

```powershell
.\scripts\setup.ps1
.\scripts\check.ps1
```

Ansible on Windows:

```powershell
wsl -d Ubuntu -- bash -lc "cd /mnt/c/dev/engineering-lab && bash scripts/setup.sh --wsl"
.\scripts\ansible-wsl.ps1 ansible --version
.\scripts\ansible-wsl.ps1 ansible-playbook ansible/playbooks/lab_health.yml
```

Use `-Distro <Name>` if the distribution is not `Ubuntu` (`wsl -l -v`).

### macOS and Linux

```bash
./scripts/setup.sh
./scripts/check.sh
./scripts/ansible-macos.sh ansible-playbook ansible/playbooks/lab_health.yml
```

## Usage

Validate the repository:

```bash
python -m engineering_lab validate
python -m engineering_lab doctor
```

Run the quality gate:

```powershell
.\scripts\check.ps1
```

```bash
./scripts/check.sh
# or
make check
```

Run Ansible through the helper so `ANSIBLE_CONFIG` and the virtualenv stay consistent:

```bash
./scripts/ansible-macos.sh ansible-lint ansible/playbooks/lab_health.yml
```

```powershell
.\scripts\ansible-wsl.ps1 ansible-playbook ansible/playbooks/lab_health.yml
```

## CI

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) is the merge gate:

| Job | Checks | Timeout |
|-----|--------|---------|
| `python` | Ruff, pytest, `engineering-lab validate` | 2 minutes |
| `shell` | `bash -n`, ShellCheck, PowerShell parse, actionlint | 2 minutes |
| `ansible` | `ansible-playbook --syntax-check`, ansible-lint | 2 minutes |

Supporting workflows:

- [`gitleaks.yml`](.github/workflows/gitleaks.yml) scans git history for secrets
- [`sbom.yml`](.github/workflows/sbom.yml) publishes a weekly SPDX SBOM
- [`scorecard.yml`](.github/workflows/scorecard.yml) runs OSSF Scorecard
- [`auto-merge.yml`](.github/workflows/auto-merge.yml) merges eligible green pull requests

## Engineering standards

- Keep secrets out of git. Copy [`.env.example`](.env.example) to `.env` locally.
- Pin GitHub Actions to commit SHAs.
- Fail closed: missing files, invalid JSON/YAML, and broken scripts fail validation.
- Prefer small, reviewable changes with a known rollback.
- Run `.\scripts\check.ps1` or `./scripts/check.sh` before opening a pull request.
- Non-security major dependency updates stay open. Security fixes merge only after checks succeed.

## Troubleshooting

| Symptom | What to check |
|---------|----------------|
| `python` / `python3` not found | Install Python 3.11+ and reopen the shell |
| `Missing virtualenv` | Run `.\scripts\setup.ps1` or `./scripts/setup.sh` |
| WSL script path errors | Use a drive-letter checkout such as `C:\dev\engineering-lab` |
| Wrong WSL distro | `wsl -l -v`, then pass `-Distro <ExactName>` |
| `ansible-galaxy` fails | Upgrade pip, confirm Galaxy is reachable, retry setup |
| CI timeout on Ansible | Re-run the job; the workflow caches pip wheels after the first run |

## Secrets and local-only configuration

- Commit [`.gitignore`](.gitignore). It is the shared rulebook for files that must not enter git.
- Put secrets in `.env`, `*.tfvars`, or your OS user profile. Those paths are ignored.
- Use Git Credential Manager or `gh auth login`. Do not embed tokens in remotes.
- Scan before push: `gitleaks detect -v`.

## Cursor IDE

This repository does not ship a per-project `mcp.json`. Configure MCP in the user Cursor directory:

| OS | MCP config | Rules |
|----|------------|-------|
| Windows | `%USERPROFILE%\.cursor\mcp.json` | `%USERPROFILE%\.cursor\rules\` |
| macOS / Linux | `~/.cursor/mcp.json` | `~/.cursor/rules/` |

## License

See [LICENSE](LICENSE).
