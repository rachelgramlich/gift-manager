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
    notes: str = ""
    closed_for: tuple[str, ...] = ()  # "Closed for" years marked done by hand, e.g. "2026"


@dataclass(frozen=True)
class Person:
    person_id: str
    name: str
    birthday: date | None = None
    occasion_ids: tuple[str, ...] = ()  # "Gift occasions" (formerly "Occasions")
    sort_order: int | None = None
    active: bool = True
    is_self: bool = False
    askable_for_wish_list: bool = True
    is_group: bool = False
    member_ids: tuple[str, ...] = ()
    notion_url: str = ""
    done_for: tuple[str, ...] = ()  # "Done for" labels like "Christmas 2026"
    card_occasion_ids: tuple[str, ...] = ()  # "Card occasions": card only, no gift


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
    added_at: str = ""  # ISO created time, used to list newest first
    price: float | None = None  # looked up from the link
    notion_url: str = ""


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
    ask_from_person_ids: tuple[str, ...] = ()  # "Ask from": who you could suggest it to
    from_person_ids: tuple[str, ...] = ()  # "From": who gave it (gifts you received)
    archived_at: str = ""  # ISO time the row was created in Archived gifts (= when archived)


CurrentItem = Idea
GiftGiven = ArchivedGift
