from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Notion-only configuration (no STORE env or local backend)."""

    model_config = SettingsConfigDict(
        env_file=(_REPO_ROOT / ".env", _REPO_ROOT / ".streamlit" / "secrets.toml"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    timezone: str = "America/New_York"
    require_auth: bool = Field(default=False, validation_alias="REQUIRE_AUTH")
    auth_email_allowlist: str = Field(default="", validation_alias="AUTH_EMAIL_ALLOWLIST")
    github_feedback_token: str = Field(default="", validation_alias="GITHUB_FEEDBACK_TOKEN")
    github_feedback_repository: str = Field(
        default="rachelgramlich/gift-manager",
        validation_alias="GITHUB_FEEDBACK_REPOSITORY",
    )
    notion_api_key: str = Field(default="", validation_alias="NOTION_API_KEY")
    notion_occasions_ds_id: str = Field(default="", validation_alias="NOTION_OCCASIONS_DS_ID")
    notion_people_ds_id: str = Field(default="", validation_alias="NOTION_PEOPLE_DS_ID")
    notion_ideas_ds_id: str = Field(default="", validation_alias="NOTION_IDEAS_DS_ID")
    notion_archived_gifts_ds_id: str = Field(
        default="", validation_alias="NOTION_ARCHIVED_GIFTS_DS_ID"
    )

    @field_validator(
        "notion_occasions_ds_id",
        "notion_people_ds_id",
        "notion_ideas_ds_id",
        "notion_archived_gifts_ds_id",
        mode="before",
    )
    @classmethod
    def _strip_collection_prefix(cls, value: object) -> object:
        if isinstance(value, str):
            return value.replace("collection://", "").strip()
        return value

    def require_notion(self) -> None:
        if not self.notion_api_key:
            raise RuntimeError("Set NOTION_API_KEY in .env or .streamlit/secrets.toml")
        for label, value in (
            ("NOTION_OCCASIONS_DS_ID", self.notion_occasions_ds_id),
            ("NOTION_PEOPLE_DS_ID", self.notion_people_ds_id),
            ("NOTION_IDEAS_DS_ID", self.notion_ideas_ds_id),
            ("NOTION_ARCHIVED_GIFTS_DS_ID", self.notion_archived_gifts_ds_id),
        ):
            if not value:
                raise RuntimeError(f"Set {label}")


@lru_cache
def get_settings() -> Settings:
    return Settings()
