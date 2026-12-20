#!/usr/bin/env bash
# Local quality gate: lint, tests, and repository validation.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_ROOT}"

if [[ -x "${REPO_ROOT}/.venv/bin/python" ]]; then
  PYTHON="${REPO_ROOT}/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON="python3"
else
  PYTHON="python"
fi

"${PYTHON}" -m ruff check src tests
"${PYTHON}" -m pytest
"${PYTHON}" -m engineering_lab validate --root "${REPO_ROOT}"

if command -v shellcheck >/dev/null 2>&1; then
  shellcheck scripts/*.sh
fi

if command -v actionlint >/dev/null 2>&1; then
  actionlint
fi

if [[ -x "${REPO_ROOT}/.venv/bin/ansible-playbook" ]]; then
  ANSIBLE_CONFIG="${REPO_ROOT}/ansible/ansible.cfg" \
    "${REPO_ROOT}/.venv/bin/ansible-playbook" --syntax-check ansible/playbooks/lab_health.yml
fi

echo "check.sh passed"
