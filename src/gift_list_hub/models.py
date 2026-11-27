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
    preferences: str = ""
    active: bool = True
    is_self: bool = False
    notion_url: str = ""


@dataclass(frozen=True)
class PersonOccasion:
    mapping_id: str
    person_id: str
    occasion_id: str
    notion_url: str = ""


@dataclass(frozen=True)
class CurrentItem:
    item_id: str
    title: str
    person_id: str
    occasion_id: str
    year: int
    purchased: bool = False
    link: str = ""
    notes: str = ""
    archived: bool = False
    notion_url: str = ""


@dataclass(frozen=True)
class GiftGiven:
    gift_id: str
    name: str
    person_id: str
    occasion_id: str
    year: int
    given_on: date | None
    what: str
    notes: str = ""
    notion_url: str = ""