from __future__ import annotations

import streamlit as st

from gift_manager.config import Settings


def require_login(settings: Settings) -> str:
    """Gate the page behind Streamlit's OIDC login when REQUIRE_AUTH is on.

    Returns the signed-in email ("" when auth is off). Stops the script if not allowed.
    """
    if not settings.require_auth:
        return ""
    if not st.user.is_logged_in:
        st.title("🎁 Gift Manager")
        st.write("Sign in to see the household gift lists.")
        st.button("Sign in with Google", on_click=st.login, type="primary")
        st.stop()
    email = str(st.user.get("email", "")).lower()
    allow = settings.auth_allowlist()
    if allow and email not in allow:
        st.error(f"{email} isn't on this household's list.")
        st.button("Sign out", on_click=st.logout)
        st.stop()
    return email
