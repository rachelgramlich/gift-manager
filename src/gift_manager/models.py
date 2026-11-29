from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal

DateSource = Literal["fixed", "person_birthday"]


@dataclass(frozen=True)
class Occasion:
    occasion_id: str
    name: str
    date_source: DateSource
    month: int | None = None
    day: int | None = None
    active: bool = True
    notion_url: str = ""


@dataclass(frozen=True)
class Person:
    person_id: str
    name: str
    birthday: date | None = None
    occasion_ids: tuple[str, ...] = ()
    sort_order: int | None = None
    active: bool = True
    is_self: bool = False
    askable_for_wish_list: bool = True
    is_group: bool = False
    member_ids: tuple[str, ...] = ()
    notion_url: str = ""


Priority = Literal["", "High", "Medium"]


@dataclass(frozen=True)
class GiftDetails:
    """Detail columns shared by Ideas and Archived gifts, so archiving loses nothing."""

    link: str = ""
    alt_link: str = ""
    size: str = ""
    color: str = ""
    quantity: int | None = None
    price: float | None = None  # rough cost of one, in dollars
    priority: Priority = ""
    recurring: bool = False
    with_person_ids: tuple[str, ...] = ()  # "With": people you're splitting a joint gift with
    ask_from_person_ids: tuple[str, ...] = ()  # "Ask from": who you could suggest it to


@dataclass(frozen=True)
class Idea:
    idea_id: str
    title: str
    recipient_id: str
    purchased: bool = False
    occasion_id: str | None = None
    year: int | None = None
    link: str = ""
    notes: str = ""
    ask_from_person_ids: tuple[str, ...] = ()
    added_year: int | None = None
    notion_url: str = ""
    alt_link: str = ""
    size: str = ""
    color: str = ""
    quantity: int | None = None
    price: float | None = None
    priority: Priority = ""
    recurring: bool = False
    with_person_ids: tuple[str, ...] = ()

    def details(self) -> GiftDetails:
        return details_of(self)


@dataclass(frozen=True)
class ArchivedGift:
    gift_id: str
    name: str
    recipient_id: str
    occasion_id: str | None = None
    year: int | None = None
    given_on: date | None = None
    what: str = ""
    purchased: bool = False
    notes: str = ""
    notion_url: str = ""
    link: str = ""
    alt_link: str = ""
    size: str = ""
    color: str = ""
    quantity: int | None = None
    price: float | None = None
    priority: Priority = ""
    recurring: bool = False
    with_person_ids: tuple[str, ...] = ()
    ask_from_person_ids: tuple[str, ...] = ()
    from_person_ids: tuple[str, ...] = ()  # "From": who gave it (gifts you received)


DETAIL_FIELDS = tuple(GiftDetails.__dataclass_fields__)


def details_of(row: Idea | ArchivedGift) -> GiftDetails:
    return GiftDetails(**{f: getattr(row, f) for f in DETAIL_FIELDS})


CurrentItem = Idea
GiftGiven = ArchivedGift
