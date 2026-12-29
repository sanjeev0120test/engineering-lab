"""Unit tests for repository validators."""

from __future__ import annotations

import json
from pathlib import Path

from engineering_lab.errors import ValidationError
from engineering_lab.validate import (
    find_repo_root,
    validate_ansible_layout,
    validate_ci_workflow,
    validate_collections,
    validate_env_example,
    validate_gitignore,
    validate_iam_policy,
    validate_repo,
    validate_scripts,
)


def test_current_repository_is_valid(repo_root: Path) -> None:
    findings = validate_repo(repo_root)
    errors = [item for item in findings if item.severity == "error"]
    assert errors == []


def test_find_repo_root_from_tests_dir(repo_root: Path) -> None:
    assert find_repo_root(repo_root / "tests") == repo_root


def test_find_repo_root_raises_for_unrelated_path(tmp_path: Path) -> None:
    try:
        find_repo_root(tmp_path)
    except ValidationError as exc:
        assert "Could not find engineering-lab root" in str(exc)
    else:
        raise AssertionError("expected ValidationError")


def test_iam_policy_rejects_invalid_json(tmp_path: Path) -> None:
    policy = tmp_path / "iam"
    policy.mkdir()
    (policy / "aws-mcp-preview-policy.json").write_text("{", encoding="utf-8")
    findings = validate_iam_policy(tmp_path)
    assert findings
    assert "Invalid JSON" in findings[0].message


def test_iam_policy_requires_statement_fields(tmp_path: Path) -> None:
    policy_dir = tmp_path / "iam"
    policy_dir.mkdir()
    (policy_dir / "aws-mcp-preview-policy.json").write_text(
        json.dumps({"Version": "2012-10-17", "Statement": [{"Effect": "Allow"}]}),
        encoding="utf-8",
    )
    messages = [item.message for item in validate_iam_policy(tmp_path)]
    assert any("Action is required" in message for message in messages)
    assert any("Resource is required" in message for message in messages)


def test_collections_require_ansible_utils(tmp_path: Path) -> None:
    ansible = tmp_path / "ansible"
    ansible.mkdir()
    (ansible / "collections.yml").write_text(
        "collections:\n  - name: community.general\n",
        encoding="utf-8",
    )
    findings = validate_collections(tmp_path)
    assert any("ansible.utils" in item.message for item in findings)


def test_env_example_rejects_live_secret(tmp_path: Path) -> None:
    (tmp_path / ".env.example").write_text("GH_TOKEN=super-secret-value\n", encoding="utf-8")
    findings = validate_env_example(tmp_path)
    assert findings
    assert "non-placeholder secret" in findings[0].message


def test_scripts_accept_current_repository(repo_root: Path) -> None:
    assert validate_scripts(repo_root) == []


def test_scripts_require_shebang_and_strict_bash(tmp_path: Path) -> None:
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "ansible-macos.sh").write_text("echo missing-guards\n", encoding="utf-8")
    messages = [item.message for item in validate_scripts(tmp_path)]
    assert any("missing shebang" in message for message in messages)
    assert any("strict bash mode" in message for message in messages)


def test_scripts_require_powershell_param_and_exit_code(tmp_path: Path) -> None:
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "ansible-wsl.ps1").write_text("Write-Host 'no guards'\n", encoding="utf-8")
    messages = [item.message for item in validate_scripts(tmp_path)]
    assert any("missing param block" in message for message in messages)
    assert any("WSL exit code" in message for message in messages)


def test_ci_workflow_accepts_current_repository(repo_root: Path) -> None:
    assert validate_ci_workflow(repo_root) == []


def test_ci_workflow_requires_jobs_and_timeout(tmp_path: Path) -> None:
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text("name: ci\n", encoding="utf-8")
    messages = [item.message for item in validate_ci_workflow(tmp_path)]
    assert any("jobs are required" in message for message in messages)
    assert any("timeout-minutes" in message for message in messages)


def test_ci_workflow_rejects_timeout_over_two_minutes(tmp_path: Path) -> None:
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text(
        "name: ci\njobs:\n  python:\n    timeout-minutes: 3\n",
        encoding="utf-8",
    )
    findings = validate_ci_workflow(tmp_path)
    assert findings
    assert "2 minutes or less" in findings[0].message


def test_gitignore_requires_secret_and_state_patterns(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text(".venv/\n", encoding="utf-8")
    messages = [item.message for item in validate_gitignore(tmp_path)]
    assert any("must ignore .env" in message for message in messages)
    assert any("must ignore *.tfstate" in message for message in messages)


def test_ansible_layout_requires_inventory_and_localhost(tmp_path: Path) -> None:
    ansible = tmp_path / "ansible"
    (ansible / "inventory").mkdir(parents=True)
    (ansible / "playbooks").mkdir()
    (ansible / "ansible.cfg").write_text("[defaults]\n", encoding="utf-8")
    (ansible / "inventory" / "localhost.ini").write_text("[lab]\n", encoding="utf-8")
    (ansible / "playbooks" / "lab_health.yml").write_text(
        "- hosts: all\n  tasks: []\n",
        encoding="utf-8",
    )
    messages = [item.message for item in validate_ansible_layout(tmp_path)]
    assert any("inventory path is not set" in message for message in messages)
    assert any("localhost is not defined" in message for message in messages)
    assert any("first play must target localhost" in message for message in messages)


def test_ci_workflow_rejects_invalid_yaml(tmp_path: Path) -> None:
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text("jobs: [\n", encoding="utf-8")
    findings = validate_ci_workflow(tmp_path)
    assert findings
    assert "Invalid YAML" in findings[0].message
