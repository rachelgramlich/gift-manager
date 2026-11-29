from __future__ import annotations

from gift_manager.models import Idea
from gift_manager.store.cached import CachedGiftStore
from gift_manager.store.memory import MemoryGiftStore


class CountingStore(MemoryGiftStore):
    def __init__(self) -> None:
        super().__init__(ideas=[Idea("a", "Pan", "p")])
        self.reads = 0

    def list_ideas(self, **kw):
        self.reads += 1
        return super().list_ideas(**kw)


def test_reads_are_cached_and_writes_invalidate() -> None:
    inner = CountingStore()
    store = CachedGiftStore(inner, ttl_seconds=60)
    store.list_ideas()
    store.list_ideas()
    assert inner.reads == 1
    store.upsert_idea(Idea("", "Book", "p"))
    assert len(store.list_ideas()) == 2
    assert inner.reads == 2
