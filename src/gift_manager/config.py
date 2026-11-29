from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parents[2]

# Data source IDs for the v2 Gift Manager hub (see docs/NOTION_SETUP.md). Not secrets.
DEFAULT_OCCASIONS_DS_ID = "425eab9e-0539-8172-8236-000b1275bcb2"
DEFAULT_PEOPLE_DS_ID = "425eab9e-0539-8101-a2d1-000ba3fb9052"
DEFAULT_IDEAS_DS_ID = "425eab9e-0539-817f-8101-000baaed4600"
DEFAULT_ARCHIVED_GIFTS_DS_ID = "425eab9e-0539-81c9-a510-000b99feab4f"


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
    # Older .env files used the un-prefixed names; both are accepted.
    notion_occasions_ds_id: str = Field(
        default=DEFAULT_OCCASIONS_DS_ID,
        validation_alias=AliasChoices("NOTION_OCCASIONS_DS_ID", "OCCASIONS_DS_ID"),
    )
    notion_people_ds_id: str = Field(
        default=DEFAULT_PEOPLE_DS_ID,
        validation_alias=AliasChoices("NOTION_PEOPLE_DS_ID", "PEOPLE_DS_ID"),
    )
    notion_ideas_ds_id: str = Field(
        default=DEFAULT_IDEAS_DS_ID,
        validation_alias=AliasChoices("NOTION_IDEAS_DS_ID", "IDEAS_DS_ID"),
    )
    notion_archived_gifts_ds_id: str = Field(
        default=DEFAULT_ARCHIVED_GIFTS_DS_ID,
        validation_alias=AliasChoices("NOTION_ARCHIVED_GIFTS_DS_ID", "ARCHIVED_GIFTS_DS_ID"),
    )
    # Run the UI against built-in sample data instead of Notion (no writes leave the process).
    demo_mode: bool = Field(default=False, validation_alias="GIFT_MANAGER_DEMO")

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

    @field_validator("demo_mode", "require_auth", mode="before")
    @classmethod
    def _blank_is_false(cls, value: object) -> object:
        return False if isinstance(value, str) and not value.strip() else value

    @property
    def notion_configured(self) -> bool:
        return bool(self.notion_api_key)

    def auth_allowlist(self) -> set[str]:
        return {e.strip().lower() for e in self.auth_email_allowlist.split(",") if e.strip()}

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
