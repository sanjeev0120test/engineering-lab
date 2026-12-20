"""Unit tests for repository validators."""

from __future__ import annotations

import json
from pathlib import Path

from engineering_lab.errors import ValidationError
from engineering_lab.validate import (
    find_repo_root,
    validate_collections,
    validate_env_example,
    validate_iam_policy,
    validate_repo,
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
