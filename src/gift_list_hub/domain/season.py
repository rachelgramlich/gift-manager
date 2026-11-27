from __future__ import annotations

from dataclasses import replace
from datetime import date

from gift_list_hub.models import CurrentItem, GiftGiven, Occasion, Person


def occasion_end_date(
    *,
    occasion: Occasion,
    person: Person,
    year: int,
) -> date | None:
    if occasion.date_source == "fixed":
        if occasion.month is None or occasion.day is None:
            return None
        return date(year, int(occasion.month), int(occasion.day))
    if occasion.date_source == "person_birthday":
        if person.birthday is None:
            return None
        b = person.birthday
        try:
            return date(year, b.month, b.day)
        except ValueError:
            return date(year, b.month, 28)
    return None


def season_is_open(*, end: date | None, today: date) -> bool:
    if end is None:
        return True
    return today <= end


def close_season_items(
    *,
    items: list[CurrentItem],
    person: Person,
    occasion: Occasion,
    year: int,
    today: date,
) -> tuple[list[GiftGiven], list[CurrentItem]]:
    """Retire purchased rows to Gifts Given; archive every item in the season."""
    end = occasion_end_date(occasion=occasion, person=person, year=year)
    if end is not None and today <= end:
        return [], items

    given: list[GiftGiven] = []
    updated: list[CurrentItem] = []
    for item in items:
        if item.archived:
            updated.append(item)
            continue
        if item.purchased:
            label = f"{year} · {person.name} · {occasion.name}"
            given.append(
                GiftGiven(
                    gift_id="",
                    name=label,
                    person_id=person.person_id,
                    occasion_id=occasion.occasion_id,
                    year=year,
                    given_on=end or today,
                    what=item.title,
                    notes=item.notes,
                )
            )
        updated.append(replace(item, archived=True))
    return given, updated