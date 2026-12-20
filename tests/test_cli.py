"""CLI tests."""

from __future__ import annotations

from pathlib import Path

from engineering_lab.cli import main


def test_validate_cli_succeeds_for_repo(repo_root: Path, capsys) -> None:
    code = main(["validate", "--root", str(repo_root)])
    captured = capsys.readouterr()
    assert code == 0
    assert "validation passed" in captured.out


def test_doctor_cli_prints_environment(repo_root: Path, capsys) -> None:
    code = main(["doctor", "--root", str(repo_root)])
    captured = capsys.readouterr()
    assert code == 0
    assert "engineering-lab" in captured.out
    assert "python" in captured.out


def test_validate_cli_fails_for_empty_root(tmp_path: Path, capsys) -> None:
    code = main(["validate", "--root", str(tmp_path)])
    captured = capsys.readouterr()
    assert code == 1
    assert "required path is missing" in captured.err
