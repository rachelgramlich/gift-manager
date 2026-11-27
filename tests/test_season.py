from __future__ import annotations

from datetime import date

from gift_list_hub.domain.season import close_season_items, occasion_end_date, season_is_open
from gift_list_hub.models import CurrentItem, Occasion, Person


def test_fixed_christmas_end() -> None:
    occ = Occasion("1", "Christmas", "fixed", month=12, day=25)
    person = Person("p", "Alex")
    assert occasion_end_date(occasion=occ, person=person, year=2025) == date(2025, 12, 25)


def test_person_birthday_end() -> None:
    occ = Occasion("1", "Birthday", "person_birthday")
    person = Person("p", "Alex", birthday=date(1988, 7, 12))
    assert occasion_end_date(occasion=occ, person=person, year=2025) == date(2025, 7, 12)


def test_close_moves_purchased_only() -> None:
    occ = Occasion("c", "Christmas", "fixed", month=12, day=25)
    person = Person("p", "Alex")
    items = [
        CurrentItem("a", "Pan", "p", "c", 2024, purchased=True),
        CurrentItem("b", "Socks", "p", "c", 2024, purchased=False),
    ]
    today = date(2025, 1, 2)
    gifts, archived = close_season_items(
        items=items,
        person=person,
        occasion=occ,
        year=2024,
        today=today,
    )
    assert len(gifts) == 1
    assert gifts[0].what == "Pan"
    assert all(i.archived for i in archived)


def test_season_open_until_end() -> None:
    assert season_is_open(end=date(2025, 12, 25), today=date(2025, 12, 25))
    assert not season_is_open(end=date(2025, 12, 25), today=date(2025, 12, 26))