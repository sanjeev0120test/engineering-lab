PYTHON ?= python3
VENV := .venv
BIN := $(VENV)/bin

.PHONY: setup lint test validate ansible-syntax check

setup:
	./scripts/setup.sh

lint:
	$(BIN)/ruff check src tests

test:
	$(BIN)/pytest

validate:
	$(BIN)/python -m engineering_lab validate --root .

ansible-syntax:
	ANSIBLE_CONFIG=$(CURDIR)/ansible/ansible.cfg $(BIN)/ansible-playbook --syntax-check ansible/playbooks/lab_health.yml

check:
	./scripts/check.sh
