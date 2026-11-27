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
    uv run streamlit run src/gift_list_hub/ui/app.py --server.port 8766 {{ARGS}}

wizard:
    @echo "Open docs/SETUP_WIZARD.md — or run \`just ui\` and go to Setup Wizard in the sidebar."

init-local-data:
    uv run python -m gift_list_hub.scripts.seed_local_data