set dotenv-load

default:
    @just --list

setup:
    uv sync --group dev
    uv run pre-commit install

sync:
    uv sync --group dev

lint-check:
    uv run ruff check

format-check:
    uv run ruff format --check

lint:
    uv run ruff check --fix

format:
    uv run ruff format

test:
    uv run pytest

# Local pre-push gate (also run by the pre-push hook): lint + format check + tests, no auto-fix
check: lint-check format-check test

# Lint GitHub Actions workflows (needs network once to fetch actionlint)
workflow-lint:
    uvx --from actionlint-py==1.7.12.25 actionlint

# What GitHub Actions runs on every PR and push to main
ci: sync workflow-lint lint-check format-check test

# Run all pre-commit hooks on every file
pre-commit:
    uv run pre-commit run --all-files

ui *ARGS:
    uv run streamlit run src/gift_manager/ui/app.py --server.port 8766 {{ARGS}}

# Run the UI on built-in sample data (no Notion needed, nothing saved)
demo *ARGS:
    GIFT_MANAGER_DEMO=1 uv run streamlit run src/gift_manager/ui/app.py --server.port 8766 {{ARGS}}

wizard:
    #!/usr/bin/env bash
    set -euo pipefail
    chmod +x scripts/setup-wizard.sh
    exec ./scripts/setup-wizard.sh

link-secrets:
    #!/usr/bin/env bash
    set -euo pipefail
    mkdir -p .streamlit
    if [[ -f secrets.toml ]]; then
      ln -sf ../secrets.toml .streamlit/secrets.toml
      echo "Linked .streamlit/secrets.toml → secrets.toml"
    else
      echo "No secrets.toml at repo root — copy secrets.toml.example to .streamlit/secrets.toml" >&2
      exit 1
    fi
