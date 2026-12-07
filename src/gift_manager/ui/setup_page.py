"""Setup status and links (no secrets are shown)."""

from __future__ import annotations

import streamlit as st

from gift_manager.config import get_settings

NOTION_HUB_URL = "https://app.notion.com/p/425eab9e05398143a195c4548b6b5aaa"

settings = get_settings()
st.title("🧭 Setup")
st.write(
    "One-time setup lives in your terminal: run `just wizard`. It asks for your Notion "
    "integration secret and writes `.streamlit/secrets.toml` locally."
)

cols = st.columns(3)
cols[0].link_button("Gift Manager hub in Notion", NOTION_HUB_URL, use_container_width=True)
cols[1].link_button(
    "Notion integrations", "https://www.notion.so/my-integrations", use_container_width=True
)
cols[2].link_button(
    "GitHub repo",
    f"https://github.com/{settings.github_feedback_repository}",
    use_container_width=True,
)

st.subheader("Status")
checks: list[tuple[str, bool, str]] = [
    ("Notion API key", settings.notion_configured, "Run `just wizard` or set NOTION_API_KEY."),
    ("Demo mode off", not settings.demo_mode, "Unset GIFT_MANAGER_DEMO to use Notion."),
    ("Google sign-in", settings.require_auth, "Optional: REQUIRE_AUTH=true for a shared deploy."),
    ("Feedback button", bool(settings.github_feedback_token), "Optional: GITHUB_FEEDBACK_TOKEN."),
]
for label, ok, hint in checks:
    st.markdown(f"{'✅' if ok else '⬜'} **{label}**" + ("" if ok else f" · :gray[{hint}]"))

connected = False
if settings.notion_configured and not settings.demo_mode:
    try:
        from gift_manager.store.factory import get_store

        store = get_store()
        occ, ppl = store.list_occasions(), store.list_people()
        connected = True
        st.success(f"Connected to Notion: {len(occ)} occasions, {len(ppl)} people.")
    except Exception as exc:  # noqa: BLE001
        st.error(f"Couldn't reach Notion: {exc}")

st.subheader("In Notion")
st.markdown(
    """
1. **People** (the app's People page, or **[GLM] People**): add everyone you buy for (and
   groups, with **Is group** + **Members**). Set **Birthday** and pick the **Gift occasions**
   (and **Card occasions**) for each person. **Sort order** sets
   the board order.
2. **[GLM] Occasions**: Birthday uses each person's birthday; fixed holidays use Month/Day.
3. Add ideas in the app (or **[GLM] Ideas**). Ticking *purchased* tags the idea with the
   occasion + year; after that date it moves to **[GLM] Archived gifts**.
"""
)
if not connected:
    st.caption("Status above updates once Notion is connected.")
