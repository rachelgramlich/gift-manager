"""Optional in-app feedback → GitHub issue (needs GITHUB_FEEDBACK_TOKEN)."""

from __future__ import annotations

import requests

from gift_manager.config import Settings


def feedback_enabled(settings: Settings) -> bool:
    return bool(settings.github_feedback_token and settings.github_feedback_repository)


def submit_feedback(settings: Settings, *, title: str, body: str, author: str = "") -> str:
    """Create an issue and return its URL. Raises requests.HTTPError on failure."""
    text = body.strip()
    if author:
        text += f"\n\n_Sent from the app by {author}_"
    resp = requests.post(
        f"https://api.github.com/repos/{settings.github_feedback_repository}/issues",
        headers={
            "Authorization": f"Bearer {settings.github_feedback_token}",
            "Accept": "application/vnd.github+json",
        },
        json={"title": title.strip()[:200], "body": text, "labels": ["feedback"]},
        timeout=15,
    )
    resp.raise_for_status()
    return str(resp.json().get("html_url", ""))
