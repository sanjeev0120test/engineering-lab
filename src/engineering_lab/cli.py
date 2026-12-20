"""Command-line interface for engineering-lab."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from engineering_lab import __version__
from engineering_lab.errors import ValidationError
from engineering_lab.validate import find_repo_root, validate_repo


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="engineering-lab",
        description="Validate the engineering-lab repository and local toolchain.",
    )
    parser.add_argument("--version", action="version", version=f"engineering-lab {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    validate = sub.add_parser("validate", help="Validate repository structure and lab files")
    validate.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Repository root (defaults to the nearest engineering-lab checkout)",
    )

    doctor = sub.add_parser("doctor", help="Run validation and print a short environment report")
    doctor.add_argument("--root", type=Path, default=None, help="Repository root")
    return parser


def _print_findings(findings: list) -> int:
    errors = [item for item in findings if item.severity == "error"]
    warnings = [item for item in findings if item.severity != "error"]
    for item in findings:
        stream = sys.stderr if item.severity == "error" else sys.stdout
        print(item.format(), file=stream)
    if errors:
        print(f"{len(errors)} error(s), {len(warnings)} warning(s)", file=sys.stderr)
        return 1
    print(f"validation passed ({len(warnings)} warning(s))")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        root = args.root.resolve() if args.root is not None else find_repo_root()
        if args.command == "doctor":
            print(f"engineering-lab {__version__}")
            print(f"python {sys.version.split()[0]}")
            print(f"root {root}")
        findings = validate_repo(root)
    except ValidationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return _print_findings(findings)


if __name__ == "__main__":
    raise SystemExit(main())
