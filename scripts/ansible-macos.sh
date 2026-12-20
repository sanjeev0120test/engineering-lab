#!/usr/bin/env bash
# Run Ansible CLI tools using the repo virtualenv at .venv (macOS / Linux native).
# One-time setup (from repo root): ./scripts/setup.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
VENV="${REPO_ROOT}/.venv"
ACTIVATE="${VENV}/bin/activate"

usage() {
  cat <<EOF
Usage: $(basename "$0") [--help] [ansible-command ...]

Activate ${VENV} and run an Ansible command from the repository root.
With no arguments, open an interactive shell with the virtualenv activated.
EOF
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  usage
  exit 0
fi

if [[ ! -f "${ACTIVATE}" ]]; then
  if ! command -v python3 >/dev/null 2>&1; then
    cat >&2 <<EOF
python3 not found on PATH. Install Python 3 (e.g. Xcode CLT: xcode-select --install, or Homebrew: brew install python) and retry.
EOF
    exit 1
  fi
  cat >&2 <<EOF
Missing virtualenv: ${VENV}

From the repository root, run once:

  ./scripts/setup.sh

Then re-run this script.
EOF
  exit 1
fi

# shellcheck source=/dev/null
source "${ACTIVATE}"
cd "${REPO_ROOT}"
export ANSIBLE_CONFIG="${REPO_ROOT}/ansible/ansible.cfg"
export ANSIBLE_COLLECTIONS_PATH="${REPO_ROOT}/.ansible/collections"

if [[ $# -eq 0 ]]; then
  exec "${SHELL:-/bin/bash}"
fi

exec "$@"
