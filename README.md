# engineering-lab

Local engineering lab for Ansible, IAM samples, and repository validation. Clone it, run one setup command, and get a checked controller plus a CI gate that finishes in well under two minutes.

[![ci](https://github.com/sanjeev0120test/engineering-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/sanjeev0120test/engineering-lab/actions/workflows/ci.yml)
[![gitleaks](https://github.com/sanjeev0120test/engineering-lab/actions/workflows/gitleaks.yml/badge.svg)](https://github.com/sanjeev0120test/engineering-lab/actions/workflows/gitleaks.yml)

## Contents

- [What this repository does](#what-this-repository-does)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Quick start](#quick-start)
- [Daily commands](#daily-commands)
- [CLI](#cli)
- [CI and merge model](#ci-and-merge-model)
- [Engineering standards](#engineering-standards)
- [Troubleshooting](#troubleshooting)
- [Security](#security)
- [License](#license)

## What this repository does

Use this repo when you need a small, repeatable lab that proves three things:

1. The checkout is structurally valid.
2. Ansible can run a localhost health playbook from a pinned virtualenv.
3. Every pull request is linted, tested, and scanned before merge.

| Outcome | How you get it |
|---------|----------------|
| Validate the tree | `python -m engineering_lab validate` |
| Prove Ansible works | `ansible-playbook ansible/playbooks/lab_health.yml` through the OS helper |
| Prove a change is safe | `.\scripts\check.ps1` or `./scripts/check.sh`, then GitHub Actions `ci` |

Windows runs Ansible in WSL. macOS and Linux run Ansible in a native `.venv`. Validation, Ruff, and pytest run in `.venv` on every OS.

## Architecture

```text
Developer laptop                         GitHub
----------------                         ------
setup.ps1 / setup.sh                     pull_request
        |                                      |
        v                                      v
   .venv  --->  ruff, pytest, validate     ci: python | shell | ansible
        |                                      |
        +--> ansible helper                    +--> gitleaks
                 |                             |
                 v                             v
        ansible/lab_health.yml            auto-merge if checks are green
                                               |
                                               v
                                         dispatch ci + gitleaks on main
```

| Path | Responsibility |
|------|----------------|
| [`src/engineering_lab/`](src/engineering_lab/) | Validation CLI and typed findings |
| [`tests/`](tests/) | Unit and CLI tests |
| [`ansible/`](ansible/) | Config, localhost inventory, health playbook, Galaxy collections |
| [`scripts/`](scripts/) | Setup, local quality gate, OS-specific Ansible launchers |
| [`iam/aws-mcp-preview-policy.json`](iam/aws-mcp-preview-policy.json) | Sample IAM policy, checked as JSON |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Merge gate: lint, tests, validation, shell, Ansible |
| [`requirements-ansible.txt`](requirements-ansible.txt) | Ansible Core and ansible-lint pins |
| [`pyproject.toml`](pyproject.toml) | Package metadata, pytest, and Ruff |

Virtualenvs stay out of git:

| Environment | Path | Used for |
|-------------|------|----------|
| Windows, macOS, Linux | `.venv/` | Validator, tests, native Ansible |
| Windows Ansible controller | `.venv-wsl/` | Ansible inside WSL |

## Prerequisites

| Tool | Required for |
|------|----------------|
| Git | Clone and pull requests |
| Python 3.11+ | Validator, tests, Ansible |
| WSL with Ubuntu | Ansible on Windows |
| [Gitleaks](https://github.com/gitleaks/gitleaks) | Optional local secret scan |

```bash
git --version
python --version
```

On Windows, use `python`. On macOS and Linux, the shell helpers use `python3`.

## Quick start

```bash
git clone https://github.com/sanjeev0120test/engineering-lab.git
cd engineering-lab
```

### Windows

Validation environment:

```powershell
.\scripts\setup.ps1
.\scripts\check.ps1
```

Expected result: Ruff reports no issues, pytest prints `10 passed`, and validation prints `validation passed`.

Ansible controller:

```powershell
wsl -d Ubuntu -- bash -lc "cd /mnt/c/dev/engineering-lab && bash scripts/setup.sh --wsl"
.\scripts\ansible-wsl.ps1 ansible --version
.\scripts\ansible-wsl.ps1 ansible-playbook ansible/playbooks/lab_health.yml
```

Replace `C:\dev\engineering-lab` with your checkout path. Use `-Distro <Name>` when the WSL distribution is not Ubuntu (`wsl -l -v`).

A successful playbook run ends with `failed=0` for `localhost`.

### macOS and Linux

```bash
chmod +x scripts/*.sh
./scripts/setup.sh
./scripts/check.sh
./scripts/ansible-macos.sh ansible-playbook ansible/playbooks/lab_health.yml
```

`setup.sh` creates `.venv`, installs the Python package and Ansible pins, and installs Galaxy collections into `.ansible/collections`.

After a Dependabot bump to [`requirements-ansible.txt`](requirements-ansible.txt), re-run setup so the local controller matches the new pins.

## Daily commands

Validate only:

```bash
python -m engineering_lab validate
python -m engineering_lab doctor
```

Full local gate:

```powershell
.\scripts\check.ps1
```

```bash
./scripts/check.sh
make check
```

Ansible through the helper, so `ANSIBLE_CONFIG` and the virtualenv stay consistent:

```powershell
.\scripts\ansible-wsl.ps1 ansible-lint ansible/playbooks/lab_health.yml
```

```bash
./scripts/ansible-macos.sh ansible-lint ansible/playbooks/lab_health.yml
```

## CLI

| Command | Purpose | Success output |
|---------|---------|----------------|
| `python -m engineering_lab validate` | Check required files, IAM JSON, Ansible layout, scripts, and CI timeouts | `validation passed (0 warning(s))` |
| `python -m engineering_lab doctor` | Print version, Python, root, then validate | version block plus `validation passed` |
| `python -m engineering_lab --version` | Print the package version | `engineering-lab 1.0.0` |

`--root PATH` points the commands at a checkout other than the current directory.

Exit codes: `0` success, `1` validation errors, `2` the root could not be resolved or a file could not be read.

## CI and merge model

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) is the merge gate. Jobs run in parallel. Each job has a two-minute timeout.

| Job | What it proves |
|-----|----------------|
| `python` | Ruff, pytest, and repository validation |
| `shell` | Bash syntax, ShellCheck, PowerShell parse, actionlint |
| `ansible` | Playbook syntax and ansible-lint |

Other workflows:

| Workflow | When it runs | Purpose |
|----------|--------------|---------|
| [`gitleaks.yml`](.github/workflows/gitleaks.yml) | Pull request, `main`, manual | Secret scan of git history |
| [`sbom.yml`](.github/workflows/sbom.yml) | Weekly and manual | SPDX SBOM artifact |
| [`scorecard.yml`](.github/workflows/scorecard.yml) | Weekly and manual | OSSF Scorecard |
| [`auto-merge.yml`](.github/workflows/auto-merge.yml) | Pull request, CI completion, hourly | Squash-merge eligible green PRs |

`main` rejects deletion and force-push. Pull requests must pass `python`, `shell`, `ansible`, and `secrets scan` before merge. Auto-merge uses `GITHUB_TOKEN`, and GitHub does not start `push` workflows for those merges. After a successful auto-merge, the workflow dispatches `ci` and `gitleaks` on `main` so the default branch is still verified.

Manual verification of `main`:

```bash
gh workflow run ci.yml --ref main
gh workflow run gitleaks.yml --ref main
gh run list --branch main --limit 10
```

## Engineering standards

- Keep secrets out of git. Copy [`.env.example`](.env.example) to `.env` locally.
- Pin GitHub Actions to commit SHAs.
- Fail closed: missing files, invalid JSON or YAML, and broken scripts fail validation.
- Re-run setup after dependency bumps.
- Run the local quality gate before opening a pull request.
- Prefer a small change with a known rollback.
- Non-security major dependency updates stay open. Security fixes merge only after checks succeed.

## Troubleshooting

| Symptom | What to do |
|---------|------------|
| `python` or `python3` not found | Install Python 3.11+ and open a new shell |
| `Missing virtualenv` | Run `.\scripts\setup.ps1` or `./scripts/setup.sh` |
| Ansible version is older than `requirements-ansible.txt` | Re-run setup for that environment |
| WSL path error | Use a drive-letter checkout such as `C:\dev\engineering-lab` |
| Wrong WSL distro | Run `wsl -l -v`, then pass `-Distro <ExactName>` |
| `ansible-galaxy` fails | Upgrade pip, confirm Galaxy is reachable, retry setup |
| CI is green on the PR but missing on `main` | Wait for the post-merge dispatch, or run the manual `gh workflow run` commands above |
| Auto-merge leaves a workflow-file PR open | Set `AUTO_MERGE_TOKEN` with contents, pull-requests, and workflows write |

## Security

- Report vulnerabilities through GitHub private vulnerability reporting. See [SECURITY.md](SECURITY.md).
- Gitleaks scans pull requests and `main`.
- [`iam/aws-mcp-preview-policy.json`](iam/aws-mcp-preview-policy.json) is a lab sample. Scope `Resource` and actions before using it in a real AWS account.
- Do not commit `.env`, virtualenvs, Terraform state, or cloud credentials.

Cursor MCP config stays in the user profile, not in this repository:

| OS | MCP config |
|----|------------|
| Windows | `%USERPROFILE%\.cursor\mcp.json` |
| macOS / Linux | `~/.cursor/mcp.json` |

## License

See [LICENSE](LICENSE).
