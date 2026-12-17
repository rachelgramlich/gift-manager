"""Short-lived read cache so Streamlit reruns don't re-query Notion on every click."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from gift_manager.models import ArchivedGift, Idea, Occasion, Person
from gift_manager.store.base import GiftStore


class CachedGiftStore(GiftStore):
    def __init__(self, inner: GiftStore, *, ttl_seconds: float = 60.0) -> None:
        self._inner = inner
        self._ttl = ttl_seconds
        self._cache: dict[tuple, tuple[float, Any]] = {}

    def clear(self) -> None:
        self._cache.clear()

    def _get(self, key: tuple, load: Callable[[], Any]) -> Any:
        hit = self._cache.get(key)
        now = time.monotonic()
        if hit and now - hit[0] < self._ttl:
            return list(hit[1])
        value = load()
        self._cache[key] = (now, value)
        return list(value)

    def list_occasions(self, *, active_only: bool = True) -> list[Occasion]:
        return self._get(
            ("occasions", active_only), lambda: self._inner.list_occasions(active_only=active_only)
        )

    def list_people(self, *, active_only: bool = True) -> list[Person]:
        return self._get(
            ("people", active_only), lambda: self._inner.list_people(active_only=active_only)
        )

    def list_ideas(self, *, occasion_id: str | None = None, year: int | None = None) -> list[Idea]:
        return self._get(
            ("ideas", occasion_id, year),
            lambda: self._inner.list_ideas(occasion_id=occasion_id, year=year),
        )

    def list_archived_gifts(self, *, recipient_id: str | None = None) -> list[ArchivedGift]:
        return self._get(
            ("archived", recipient_id),
            lambda: self._inner.list_archived_gifts(recipient_id=recipient_id),
        )

    def upsert_idea(self, idea: Idea) -> Idea:
        self.clear()
        return self._inner.upsert_idea(idea)

    def upsert_person(self, person: Person) -> Person:
        self.clear()
        return self._inner.upsert_person(person)

    def upsert_occasion(self, occasion: Occasion) -> Occasion:
        self.clear()
        return self._inner.upsert_occasion(occasion)

    def update_archived_gift(self, gift: ArchivedGift) -> ArchivedGift:
        self.clear()
        return self._inner.update_archived_gift(gift)

    def append_archived_gifts(self, rows: list[ArchivedGift]) -> None:
        self.clear()
        self._inner.append_archived_gifts(rows)

    def delete_archived_gifts(self, gift_ids: list[str]) -> None:
        self.clear()
        self._inner.delete_archived_gifts(gift_ids)

    def save_ideas(self, ideas: list[Idea]) -> None:
        self.clear()
        self._inner.save_ideas(ideas)

    def set_done_for(self, person_id: str, labels: tuple[str, ...]) -> None:
        self.clear()
        self._inner.set_done_for(person_id, labels)

    def set_closed_for(self, occasion_id: str, years: tuple[str, ...]) -> None:
        self.clear()
        self._inner.set_closed_for(occasion_id, years)

    def delete_ideas(self, idea_ids: list[str]) -> None:
        self.clear()
        self._inner.delete_ideas(idea_ids)
