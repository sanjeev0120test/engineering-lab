#!/usr/bin/env bash
# Create a local virtualenv and install lab + Ansible dependencies.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_ROOT}"

USE_WSL=0
if [[ "${1:-}" == "--wsl" ]]; then
  USE_WSL=1
fi

if [[ "${USE_WSL}" -eq 1 ]]; then
  VENV="${REPO_ROOT}/.venv-wsl"
else
  VENV="${REPO_ROOT}/.venv"
fi

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
  echo "Python interpreter not found: ${PYTHON_BIN}" >&2
  exit 1
fi

"${PYTHON_BIN}" -m venv "${VENV}"
# shellcheck source=/dev/null
source "${VENV}/bin/activate"
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m pip install -r requirements-ansible.txt
export ANSIBLE_COLLECTIONS_PATH="${REPO_ROOT}/.ansible/collections"
ansible-galaxy collection install -r ansible/collections.yml
echo "Setup complete. Virtualenv: ${VENV}"
