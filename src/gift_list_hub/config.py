from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(_REPO_ROOT / ".env", _REPO_ROOT / ".streamlit" / "secrets.toml"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    store: Literal["local", "notion"] = "local"
    timezone: str = "America/New_York"
    local_data_path: Path = Field(
        default_factory=lambda: _REPO_ROOT / ".local" / "gift_list_hub" / "data.json",
        validation_alias="LOCAL_DATA_PATH",
    )
    notion_api_key: str = Field(default="", validation_alias="NOTION_API_KEY")
    notion_occasions_ds_id: str = Field(default="", validation_alias="OCCASIONS_DS_ID")
    notion_people_ds_id: str = Field(default="", validation_alias="PEOPLE_DS_ID")
    notion_person_occasions_ds_id: str = Field(
        default="", validation_alias="PERSON_OCCASIONS_DS_ID"
    )
    notion_current_items_ds_id: str = Field(default="", validation_alias="CURRENT_ITEMS_DS_ID")
    notion_gifts_given_ds_id: str = Field(default="", validation_alias="GIFTS_GIVEN_DS_ID")

    @field_validator(
        "notion_occasions_ds_id",
        "notion_people_ds_id",
        "notion_person_occasions_ds_id",
        "notion_current_items_ds_id",
        "notion_gifts_given_ds_id",
        mode="before",
    )
    @classmethod
    def _strip_collection_prefix(cls, value: object) -> object:
        if isinstance(value, str):
            return value.replace("collection://", "").strip()
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()