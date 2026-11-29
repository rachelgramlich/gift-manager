from __future__ import annotations

from datetime import date

from gift_manager.domain.season import days_until, occasion_end_date, season_is_open
from gift_manager.models import Occasion, Person

XMAS = Occasion("x", "Christmas", "fixed", month=12, day=25)
BDAY = Occasion("b", "Birthday", "person_birthday")


def test_fixed_end_date() -> None:
    end = occasion_end_date(occasion=XMAS, person=Person("p", "A"), year=2026)
    assert end == date(2026, 12, 25)


def test_birthday_end_date_uses_person() -> None:
    person = Person("p", "A", birthday=date(1988, 7, 12))
    assert occasion_end_date(occasion=BDAY, person=person, year=2026) == date(2026, 7, 12)


def test_leap_day_birthday_falls_back_to_feb_28() -> None:
    person = Person("p", "A", birthday=date(2000, 2, 29))
    assert occasion_end_date(occasion=BDAY, person=person, year=2027) == date(2027, 2, 28)


def test_missing_dates_return_none() -> None:
    assert occasion_end_date(occasion=BDAY, person=Person("g", "Group"), year=2026) is None
    no_day = Occasion("o", "Odd", "fixed", month=3)
    assert occasion_end_date(occasion=no_day, person=Person("p", "A"), year=2026) is None


def test_season_open_through_end_day() -> None:
    end = date(2026, 12, 25)
    assert season_is_open(end=end, today=date(2026, 12, 25))
    assert not season_is_open(end=end, today=date(2026, 12, 26))


def test_undated_season_open_until_year_ends() -> None:
    assert season_is_open(end=None, today=date(2026, 12, 31), year=2026)
    assert not season_is_open(end=None, today=date(2027, 1, 1), year=2026)


def test_days_until() -> None:
    assert days_until(date(2026, 12, 25), date(2026, 11, 29)) == 26
    assert days_until(None, date(2026, 11, 29)) is None
