from __future__ import annotations

from gift_list_hub.config import get_settings
from gift_list_hub.store.base import GiftStore
from gift_list_hub.store.local import LocalGiftStore


def get_store() -> GiftStore:
    settings = get_settings()
    if settings.store == "notion":
        msg = "Notion store is planned for v1.1 — use STORE=local for now."
        raise NotImplementedError(msg)
    return LocalGiftStore(settings.local_data_path)