#!/usr/bin/env bash
# Gift Manager — interactive setup wizard (run: just wizard)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

SECRETS_FILE="${SECRETS_FILE:-$ROOT/.streamlit/secrets.toml}"
EXAMPLE="$ROOT/secrets.toml.example"

if [[ -t 1 ]] && command -v tput >/dev/null 2>&1 && [[ "$(tput colors 2>/dev/null || echo 0)" -ge 8 ]]; then
  BOLD=$(tput bold); DIM=$(tput dim); RESET=$(tput sgr0)
  BLUE=$(tput setaf 4); GREEN=$(tput setaf 2); YELLOW=$(tput setaf 3)
else
  BOLD=""; DIM=""; RESET=""; BLUE=""; GREEN=""; YELLOW=""
fi

TOTAL_STAGES=5
_STAGE=0

_clear() {
  [[ -t 1 ]] || return 0
  if command -v tput >/dev/null 2>&1 && tput clear 2>/dev/null; then return 0; fi
  printf '\033[2J\033[3J\033[H'
}

stage() {
  _clear
  _STAGE=$((_STAGE + 1))
  printf '\n%s%s▸ Step %s/%s · %s%s\n\n' "$BOLD" "$BLUE" "$_STAGE" "$TOTAL_STAGES" "$1" "$RESET"
}

say() { printf '  %s\n' "$1"; }
step() { printf '  %s•%s %s\n' "$BLUE" "$RESET" "$1"; }
note() { printf '  %s%s%s\n' "$DIM" "$1" "$RESET"; }
pause() {
  printf '  %s%s%s ' "$DIM" "${1:-Press Enter when done}" "$RESET"
  read -r _ || true
}

open_url() {
  local url="$1"
  printf '  %s↗ %s%s\n' "$GREEN" "$url" "$RESET"
  if command -v open >/dev/null 2>&1; then
    open "$url" 2>/dev/null || note "Open this URL in your browser: $url"
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$url" 2>/dev/null || note "Open this URL in your browser: $url"
  else
    note "Open this URL in your browser: $url"
  fi
}

ask_secret() {
  local prompt="$1" input=""
  printf '  %s%s%s ' "$BOLD" "$prompt" "$RESET"
  read -rs input || true
  printf '\n'
  printf '%s' "$input"
}

banner() {
  _clear
  printf '\n%s%sGift Manager — setup wizard%s\n' "$BOLD" "$BLUE" "$RESET"
  note "Run this in your terminal (not in Streamlit). It writes .streamlit/secrets.toml"
  note "Never paste Notion secrets in chat — only here, locally."
  pause "Press Enter to start"
}

finish() {
  _clear
  printf '\n%s%s✓ Setup file written%s\n\n' "$BOLD" "$GREEN" "$RESET"
  say "Next:"
  step "just ui"
  say "Open http://127.0.0.1:8766"
  note "Cloud + Google login: docs/SETUP_WIZARD.md (Streamlit Cloud section)"
  printf '\n'
}

write_secrets_toml() {
  local api_key="$1"
  mkdir -p "$(dirname "$SECRETS_FILE")"
  umask 077
  cat > "$SECRETS_FILE" << EOF
# Written by: just wizard ($(date -u +%Y-%m-%dT%H:%MZ))

TIMEZONE = "America/New_York"

REQUIRE_AUTH = false
AUTH_EMAIL_ALLOWLIST = ""

NOTION_API_KEY = "$api_key"
NOTION_OCCASIONS_DS_ID = "425eab9e-0539-8172-8236-000b1275bcb2"
NOTION_PEOPLE_DS_ID = "425eab9e-0539-8101-a2d1-000ba3fb9052"
NOTION_IDEAS_DS_ID = "425eab9e-0539-817f-8101-000baaed4600"
NOTION_ARCHIVED_GIFTS_DS_ID = "425eab9e-0539-81c9-a510-000b99feab4f"

GITHUB_FEEDBACK_REPOSITORY = "rachelgramlich/gift-manager"
GITHUB_FEEDBACK_TOKEN = ""

# Tables go last: in TOML every key after a [table] header belongs to that table.
[auth]
redirect_uri = "http://localhost:8766/oauth2callback"
client_id = ""
client_secret = ""
cookie_secret = ""
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
EOF
  chmod 600 "$SECRETS_FILE" 2>/dev/null || true
  printf '  %s✓ wrote%s %s\n' "$GREEN" "$RESET" "$SECRETS_FILE"
}

test_notion() {
  if ! command -v uv >/dev/null 2>&1; then
    note "Skip test: uv not installed (brew install uv)"
    return 0
  fi
  say "Testing Notion connection…"
  if uv run python -c "
from gift_manager.config import get_settings
from gift_manager.store.factory import get_store
get_settings().require_notion()
s = get_store()
print(f'OK: {len(s.list_occasions())} occasions, {len(s.list_people())} people')
" 2>/dev/null; then
    printf '  %s✓ Notion connection works%s\n' "$GREEN" "$RESET"
  else
    printf '  %s⚠ Could not reach Notion — check integration connection on workspace page%s\n' \
      "$YELLOW" "$RESET"
  fi
}

main() {
  banner

  stage "Accounts"
  say "You need GitHub and Notion (same as grocery / maintenance hubs)."
  pause

  stage "Notion integration"
  step "Create integration: My integrations → New → name Gift Manager"
  step "Permissions: Read, Update, Insert"
  step "Connect it to the Gift Hub workspace page"
  open_url "https://www.notion.so/my-integrations"
  open_url "https://app.notion.com/p/425eab9e05398143a195c4548b6b5aaa"
  pause "When connected and you copied secret_…, press Enter"

  stage "Secrets file"
  if [[ -f "$SECRETS_FILE" ]]; then
    note "Existing $SECRETS_FILE will be overwritten (backup first if needed)."
  elif [[ -f "$EXAMPLE" ]]; then
    note "Using IDs from secrets.toml.example / docs/NOTION_SETUP.md"
  fi
  api_key="$(ask_secret "Paste NOTION_API_KEY (secret_…, hidden):")"
  if [[ -z "$api_key" ]]; then
    printf '  %s✗ No API key — aborting%s\n' "$YELLOW" "$RESET"
    exit 1
  fi
  write_secrets_toml "$api_key"

  stage "Verify"
  test_notion
  pause

  stage "Run the app"
  say "Start the UI:"
  step "just ui   # or: uv run streamlit run src/gift_manager/ui/app.py --server.port 8766"
  pause

  finish
}

main "$@"
