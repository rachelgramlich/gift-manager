from __future__ import annotations

from typing import Protocol

from gift_manager.models import ArchivedGift, Idea, Occasion, Person


class GiftStore(Protocol):
    def list_occasions(self, *, active_only: bool = True) -> list[Occasion]: ...

    def list_people(self, *, active_only: bool = True) -> list[Person]: ...

    def list_ideas(self, *, occasion_id: str | None = None, year: int | None = None) -> list[Idea]:
        """All ideas; when a filter is given, only ideas tagged with that occasion/year."""
        ...

    def list_archived_gifts(self, *, recipient_id: str | None = None) -> list[ArchivedGift]: ...

    def upsert_idea(self, idea: Idea) -> Idea:
        """Create (empty idea_id) or update an idea; returns the stored row."""
        ...

    def upsert_person(self, person: Person) -> Person:
        """Create (empty person_id) or update a People row; returns the stored row."""
        ...

    def upsert_occasion(self, occasion: Occasion) -> Occasion:
        """Create (empty occasion_id) or update an Occasions row; returns the stored row."""
        ...

    def append_archived_gifts(self, rows: list[ArchivedGift]) -> None: ...

    def update_archived_gift(self, gift: ArchivedGift) -> ArchivedGift:
        """Rewrite an Archived gifts row (fix the year, notes, who it was for...)."""
        ...

    def delete_archived_gifts(self, gift_ids: list[str]) -> None:
        """Remove rows from Archived gifts (Notion: move to trash, recoverable)."""
        ...

    def save_ideas(self, ideas: list[Idea]) -> None: ...

    def set_done_for(self, person_id: str, labels: tuple[str, ...]) -> None:
        """Replace a person's "Done for" labels (e.g. ("Christmas 2026",))."""
        ...

    def set_closed_for(self, occasion_id: str, years: tuple[str, ...]) -> None:
        """Replace an occasion's "Closed for" years (holidays marked done by hand)."""
        ...

    def delete_ideas(self, idea_ids: list[str]) -> None:
        """Remove ideas from the active list (Notion: move to trash, recoverable)."""
        ...


def filter_ideas(ideas: list[Idea], *, occasion_id: str | None, year: int | None) -> list[Idea]:
    out = ideas
    if occasion_id is not None:
        out = [i for i in out if i.occasion_id == occasion_id]
    if year is not None:
        out = [i for i in out if i.year == year]
    return out
