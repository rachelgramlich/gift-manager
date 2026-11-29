set dotenv-load

default:
    @just --list

setup:
    uv sync --group dev

sync:
    uv sync --group dev

lint:
    uv run ruff check

format:
    uv run ruff format

test:
    uv run pytest

check: lint test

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
