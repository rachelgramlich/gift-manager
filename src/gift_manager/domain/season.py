"""Occasion dates and season status (pure functions, no I/O)."""

from __future__ import annotations

from datetime import date

from gift_manager.models import Occasion, Person


def occasion_end_date(*, occasion: Occasion, person: Person, year: int) -> date | None:
    """The day the occasion happens for this recipient in `year` (None if unknown)."""
    if occasion.date_source == "fixed":
        if occasion.month is None or occasion.day is None:
            return None
        try:
            return date(year, int(occasion.month), int(occasion.day))
        except ValueError:
            return None
    if occasion.date_source == "person_birthday":
        if person.birthday is None:
            return None
        b = person.birthday
        try:
            return date(year, b.month, b.day)
        except ValueError:  # Feb 29 birthday in a non-leap year
            return date(year, 2, 28)
    return None


def season_is_open(*, end: date | None, today: date, year: int | None = None) -> bool:
    """Open through the end date. Without a date, open until the calendar year is over."""
    if end is None:
        return year is None or year >= today.year
    return today <= end


def days_until(end: date | None, today: date) -> int | None:
    return None if end is None else (end - today).days
