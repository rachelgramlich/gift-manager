from __future__ import annotations

from typing import Protocol

from gift_list_hub.models import CurrentItem, GiftGiven, Occasion, Person, PersonOccasion


class GiftStore(Protocol):
    def list_occasions(self, *, active_only: bool = True) -> list[Occasion]: ...

    def list_people(self, *, active_only: bool = True) -> list[Person]: ...

    def list_person_occasions(self) -> list[PersonOccasion]: ...

    def list_current_items(
        self,
        *,
        occasion_id: str | None = None,
        year: int | None = None,
        include_archived: bool = False,
    ) -> list[CurrentItem]: ...

    def list_gifts_given(self, *, person_id: str | None = None) -> list[GiftGiven]: ...

    def upsert_current_item(self, item: CurrentItem) -> CurrentItem: ...

    def append_gifts_given(self, rows: list[GiftGiven]) -> None: ...

    def save_current_items(self, items: list[CurrentItem]) -> None: ...