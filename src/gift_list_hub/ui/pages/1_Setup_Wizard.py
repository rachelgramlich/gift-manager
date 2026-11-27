"""In-app checklist for manual setup steps (links only — no secrets)."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from gift_list_hub.config import get_settings

_REPO_ROOT = Path(__file__).resolve().parents[4]
_WIZARD_MD = _REPO_ROOT / "docs" / "SETUP_WIZARD.md"

st.set_page_config(page_title="Setup Wizard", page_icon="🧙", layout="wide")
st.title("Gift List Wizard — setup")

settings = get_settings()

st.markdown(
    """
Use this page while you work through one-time setup. Full checklist with copy-paste commands
is in the repo: `docs/SETUP_WIZARD.md`.
"""
)

st.link_button(
    "Open Gift Hub in Notion",
    "https://app.notion.com/p/425eab9e05398143a195c4548b6b5aaa",
    use_container_width=False,
)
st.link_button(
    "GitHub repo",
    "https://github.com/rachelgramlich/gift-list-hub",
    use_container_width=False,
)
st.link_button(
    "Create Notion integration",
    "https://www.notion.so/my-integrations",
    use_container_width=False,
)

st.divider()
st.subheader("Environment snapshot")

cols = st.columns(2)
with cols[0]:
    st.metric("STORE", settings.store)
    st.metric("Timezone", settings.timezone)
with cols[1]:
    has_key = bool(settings.notion_api_key)
    st.metric("NOTION_API_KEY", "set" if has_key else "missing")
    ds_ok = all(
        [
            settings.notion_occasions_ds_id,
            settings.notion_people_ds_id,
            settings.notion_person_occasions_ds_id,
            settings.notion_current_items_ds_id,
            settings.notion_gifts_given_ds_id,
        ]
    )
    st.metric("Data source IDs", "set" if ds_ok else "incomplete")

local_exists = settings.local_data_path.exists()
st.metric("Local data file", "found" if local_exists else "run `just init-local-data`")

if settings.store == "notion" and not has_key:
    st.warning("Add NOTION_API_KEY to `.env` or `.streamlit/secrets.toml`.")

st.divider()
st.subheader("Checklist (manual)")

steps = [
    ("Clone `gift-list-hub` and run `just setup`", True),
    ("Create Notion integration and connect it to Gift Hub", has_key or settings.store == "local"),
    ("Copy `.env.example` → `.env` with data source IDs", ds_ok or settings.store == "local"),
    ("Add people, birthdays, and Preferences in [GLH] People", False),
    ("Map each person × occasion in [GLH] Person Occasions", False),
    ("Add Current Items for this season (Occasion + Year)", local_exists),
    ("Optional: deploy Streamlit Cloud (see SETUP_WIZARD.md Phase 6)", False),
]

for label, done in steps:
    icon = "✅" if done else "⬜"
    st.markdown(f"{icon} {label}")

st.caption("Notion people/mapping checks require the Notion store (v1.1).")

if _WIZARD_MD.exists():
    with st.expander("Full wizard document (from repo)"):
        st.markdown(_WIZARD_MD.read_text(encoding="utf-8"))