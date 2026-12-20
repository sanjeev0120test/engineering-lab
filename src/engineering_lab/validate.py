"""Repository validators for the engineering lab."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

from engineering_lab.errors import Finding, ValidationError

REQUIRED_PATHS = (
    "README.md",
    "LICENSE",
    "pyproject.toml",
    ".gitignore",
    ".env.example",
    "requirements-ansible.txt",
    "ansible/collections.yml",
    "ansible/ansible.cfg",
    "ansible/inventory/localhost.ini",
    "ansible/playbooks/lab_health.yml",
    "iam/aws-mcp-preview-policy.json",
    "scripts/ansible-macos.sh",
    "scripts/ansible-wsl.ps1",
    "scripts/setup.sh",
    "scripts/setup.ps1",
    "scripts/check.sh",
    "scripts/check.ps1",
    ".github/workflows/ci.yml",
    ".github/workflows/gitleaks.yml",
)

SECRET_ASSIGNMENT = re.compile(
    r"^(?!\s*#)\s*(?:export\s+)?([A-Z0-9_]*(?:SECRET|TOKEN|PASSWORD|KEY)[A-Z0-9_]*)\s*=\s*(.+)$",
    re.IGNORECASE,
)
PLACEHOLDER_VALUES = {"", '""', "''", "changeme", "replace-me", "<redacted>"}


def find_repo_root(start: Path | None = None) -> Path:
    """Locate the repository root from *start* or the current working directory."""
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / "pyproject.toml").is_file() and (candidate / "ansible").is_dir():
            return candidate
    raise ValidationError(f"Could not find engineering-lab root from {current}")


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValidationError(f"Unable to read {path}: {exc}") from exc


def _load_yaml(path: Path) -> Any:
    try:
        return yaml.safe_load(_read_text(path))
    except yaml.YAMLError as exc:
        raise ValidationError(f"Invalid YAML in {path}: {exc}") from exc


def _load_json(path: Path) -> Any:
    try:
        return json.loads(_read_text(path))
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid JSON in {path}: {exc}") from exc


def validate_required_paths(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for relative in REQUIRED_PATHS:
        if not (root / relative).exists():
            findings.append(Finding(relative, "required path is missing"))
    return findings


def validate_gitignore(root: Path) -> list[Finding]:
    path = root / ".gitignore"
    if not path.is_file():
        return [Finding(".gitignore", "required path is missing")]
    text = _read_text(path)
    findings: list[Finding] = []
    for needle in (".env", ".venv/", "*.tfstate"):
        if needle not in text:
            findings.append(Finding(".gitignore", f"must ignore {needle}"))
    return findings


def validate_env_example(root: Path) -> list[Finding]:
    path = root / ".env.example"
    if not path.is_file():
        return [Finding(".env.example", "required path is missing")]
    findings: list[Finding] = []
    for line_no, raw in enumerate(_read_text(path).splitlines(), start=1):
        match = SECRET_ASSIGNMENT.match(raw)
        if not match:
            continue
        value = match.group(2).strip().strip("\"'")
        if value.lower() not in PLACEHOLDER_VALUES:
            findings.append(
                Finding(
                    ".env.example",
                    f"line {line_no} assigns a non-placeholder secret value",
                )
            )
    return findings


def validate_collections(root: Path) -> list[Finding]:
    path = root / "ansible" / "collections.yml"
    if not path.is_file():
        return [Finding("ansible/collections.yml", "required path is missing")]
    try:
        data = _load_yaml(path)
    except ValidationError as exc:
        return [Finding("ansible/collections.yml", str(exc))]
    if not isinstance(data, dict) or not isinstance(data.get("collections"), list):
        return [Finding("ansible/collections.yml", "must contain a collections list")]
    findings: list[Finding] = []
    names: list[str] = []
    for index, item in enumerate(data["collections"]):
        if not isinstance(item, dict) or not item.get("name"):
            findings.append(
                Finding("ansible/collections.yml", f"collections[{index}] needs a name")
            )
            continue
        names.append(str(item["name"]))
    if "ansible.utils" not in names:
        findings.append(Finding("ansible/collections.yml", "ansible.utils must be listed"))
    return findings


def validate_ansible_layout(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    cfg = root / "ansible" / "ansible.cfg"
    if cfg.is_file():
        text = _read_text(cfg)
        if "inventory" not in text:
            findings.append(Finding("ansible/ansible.cfg", "inventory path is not set"))
    inventory = root / "ansible" / "inventory" / "localhost.ini"
    if inventory.is_file() and "localhost" not in _read_text(inventory):
        findings.append(Finding("ansible/inventory/localhost.ini", "localhost is not defined"))
    playbook = root / "ansible" / "playbooks" / "lab_health.yml"
    if playbook.is_file():
        try:
            data = _load_yaml(playbook)
        except ValidationError as exc:
            return [Finding("ansible/playbooks/lab_health.yml", str(exc))]
        if not isinstance(data, list) or not data:
            findings.append(
                Finding("ansible/playbooks/lab_health.yml", "playbook must be a non-empty list")
            )
        elif not isinstance(data[0], dict) or data[0].get("hosts") != "localhost":
            findings.append(
                Finding("ansible/playbooks/lab_health.yml", "first play must target localhost")
            )
    return findings


def validate_iam_policy(root: Path) -> list[Finding]:
    path = root / "iam" / "aws-mcp-preview-policy.json"
    if not path.is_file():
        return [Finding("iam/aws-mcp-preview-policy.json", "required path is missing")]
    try:
        data = _load_json(path)
    except ValidationError as exc:
        return [Finding("iam/aws-mcp-preview-policy.json", str(exc))]
    findings: list[Finding] = []
    if not isinstance(data, dict):
        return [Finding("iam/aws-mcp-preview-policy.json", "policy must be a JSON object")]
    if data.get("Version") != "2012-10-17":
        findings.append(
            Finding("iam/aws-mcp-preview-policy.json", "Version must be 2012-10-17")
        )
    statements = data.get("Statement")
    if not isinstance(statements, list) or not statements:
        findings.append(
            Finding("iam/aws-mcp-preview-policy.json", "Statement must be a non-empty list")
        )
        return findings
    for index, statement in enumerate(statements):
        prefix = f"Statement[{index}]"
        if not isinstance(statement, dict):
            findings.append(
                Finding("iam/aws-mcp-preview-policy.json", f"{prefix} must be an object")
            )
            continue
        if statement.get("Effect") not in {"Allow", "Deny"}:
            findings.append(
                Finding("iam/aws-mcp-preview-policy.json", f"{prefix}.Effect must be Allow or Deny")
            )
        if "Action" not in statement:
            findings.append(
                Finding("iam/aws-mcp-preview-policy.json", f"{prefix}.Action is required")
            )
        if "Resource" not in statement:
            findings.append(
                Finding("iam/aws-mcp-preview-policy.json", f"{prefix}.Resource is required")
            )
    return findings


def validate_scripts(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    bash_script = root / "scripts" / "ansible-macos.sh"
    if bash_script.is_file():
        first = _read_text(bash_script).splitlines()[:1]
        if not first or not first[0].startswith("#!"):
            findings.append(Finding("scripts/ansible-macos.sh", "missing shebang"))
        if "set -euo pipefail" not in _read_text(bash_script):
            findings.append(Finding("scripts/ansible-macos.sh", "must enable strict bash mode"))
    ps_script = root / "scripts" / "ansible-wsl.ps1"
    if ps_script.is_file():
        text = _read_text(ps_script)
        if "param(" not in text:
            findings.append(Finding("scripts/ansible-wsl.ps1", "missing param block"))
        if "LASTEXITCODE" not in text:
            findings.append(Finding("scripts/ansible-wsl.ps1", "must propagate the WSL exit code"))
    return findings


def validate_ci_workflow(root: Path) -> list[Finding]:
    path = root / ".github" / "workflows" / "ci.yml"
    if not path.is_file():
        return [Finding(".github/workflows/ci.yml", "required path is missing")]
    try:
        data = _load_yaml(path)
    except ValidationError as exc:
        return [Finding(".github/workflows/ci.yml", str(exc))]
    if not isinstance(data, dict):
        return [Finding(".github/workflows/ci.yml", "workflow must be a mapping")]
    findings: list[Finding] = []
    if "jobs" not in data:
        findings.append(Finding(".github/workflows/ci.yml", "jobs are required"))
    timeout_ok = False
    jobs = data.get("jobs") or {}
    if isinstance(jobs, dict):
        for job in jobs.values():
            if isinstance(job, dict) and isinstance(job.get("timeout-minutes"), int):
                timeout_ok = True
                if job["timeout-minutes"] > 2:
                    findings.append(
                        Finding(
                            ".github/workflows/ci.yml",
                            "each CI job timeout must be 2 minutes or less",
                        )
                    )
    if not timeout_ok:
        findings.append(Finding(".github/workflows/ci.yml", "jobs must set timeout-minutes"))
    return findings


def collect_findings(root: Path) -> list[Finding]:
    """Run every validator and return findings."""
    findings: list[Finding] = []
    findings.extend(validate_required_paths(root))
    findings.extend(validate_gitignore(root))
    findings.extend(validate_env_example(root))
    findings.extend(validate_collections(root))
    findings.extend(validate_ansible_layout(root))
    findings.extend(validate_iam_policy(root))
    findings.extend(validate_scripts(root))
    findings.extend(validate_ci_workflow(root))
    return findings


def validate_repo(root: Path | None = None) -> list[Finding]:
    """Validate *root* or the discovered repository root."""
    repo_root = root.resolve() if root is not None else find_repo_root()
    return collect_findings(repo_root)
