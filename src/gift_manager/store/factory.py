from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from gift_manager.config import Settings, get_settings
from gift_manager.store.base import GiftStore
from gift_manager.store.cached import CachedGiftStore


def get_store(settings: Settings | None = None) -> GiftStore:
    """Notion store (cached), or the in-memory sample store when GIFT_MANAGER_DEMO=1."""
    settings = settings or get_settings()
    if settings.demo_mode:
        from gift_manager.store.memory import demo_store

        return demo_store(datetime.now(ZoneInfo(settings.timezone)).date())
    from gift_manager.store.notion import NotionGiftStore

    return CachedGiftStore(NotionGiftStore(settings))
