from __future__ import annotations

from datetime import date

from gift_manager.models import Idea, Occasion, Person
from gift_manager.ui.view import (
    board_stats,
    card_header_html,
    card_meta,
    header_countdown,
    idea_subline,
    initials,
    status_tag,
)

XMAS = Occasion("x", "Christmas", "fixed", month=12, day=25)
BDAY = Occasion("b", "Birthday", "person_birthday")
TODAY = date(2026, 11, 29)
ME = Person("me", "Me", None, ("x",), is_self=True)
SAM = Person("sam", "Sam", date(1990, 7, 12), ("x", "b"))
MOM = Person("mom", "Mom", date(1960, 12, 30), ("x", "b"))
GRP = Person("g", "Smiths", None, ("x",), is_group=True, member_ids=("mom", "sam"))


def test_status_tags() -> None:
    end = date(2026, 12, 25)
    bought = [Idea("1", "Pan", "sam", True, "x", 2026)]
    assert status_tag(ME, [], end=end, today=TODAY, year=2026).label == "Your list"
    assert status_tag(SAM, bought, end=end, today=TODAY, year=2026).label == "Covered"
    tag = status_tag(MOM, [Idea("2", "Book", "mom")], end=end, today=TODAY, year=2026)
    assert (tag.label, tag.color) == ("Needs a gift", "orange")
    assert status_tag(SAM, [], end=date(2026, 7, 12), today=TODAY, year=2026).label == "Past"


def test_stats_count_coverage_without_self() -> None:
    grouped = {
        "sam": [Idea("1", "Pan", "sam", True, "x", 2026), Idea("2", "Book", "sam")],
        "me": [Idea("3", "Socks", "me", True, "x", 2026)],
    }
    stats = board_stats([ME, SAM, MOM], grouped)
    assert (stats.recipients, stats.covered, stats.to_cover) == (3, 1, 2)
    assert (stats.bought, stats.open_ideas) == (2, 1)


def test_header_countdown_fixed_and_birthday() -> None:
    assert header_countdown(XMAS, [SAM], year=2026, today=TODAY) == "26 days to go · Fri Dec 25"
    assert header_countdown(BDAY, [SAM, MOM], year=2026, today=TODAY) == (
        "Next: Mom in 31 days · Dec 30"
    )
    assert header_countdown(BDAY, [SAM], year=2026, today=TODAY) == "No more birthdays this year"


def test_card_meta_notes_nearby_birthday_and_group_members() -> None:
    people = {p.person_id: p for p in (SAM, MOM)}
    meta = card_meta(MOM, [], occasion=XMAS, year=2026, people_by_id=people)
    assert meta == "0 bought · 0 ideas · birthday Dec 30 (5 days later)"
    assert card_meta(SAM, [], occasion=XMAS, year=2026, people_by_id=people) == (
        "0 bought · 0 ideas"
    )
    assert card_meta(GRP, [], occasion=XMAS, year=2026, people_by_id=people).startswith(
        "Group · Mom, Sam · "
    )
    assert card_meta(SAM, [], occasion=BDAY, year=2026, people_by_id=people).endswith("Jul 12")


def test_header_html_escapes_names() -> None:
    html = card_header_html(
        Person("p", "<b>Al</b>"),
        status_tag(Person("p", "Al"), [], end=None, today=TODAY, year=2026),
    )
    assert "<b>Al</b>" not in html and "&lt;b&gt;" in html
    assert initials(ME) == "Me" and initials(GRP) == "👥" and initials(SAM) == "S"


def test_idea_subline() -> None:
    idea = Idea(
        "1", "Pan", "sam", True, link="https://x.test", notes="n", ask_from_person_ids=("mom",)
    )
    assert idea_subline(idea, {"mom": MOM}) == (
        "Bought · [link ↗](https://x.test) · :blue-badge[ask Mom] · n"
    )


def test_idea_subline_shows_new_detail_fields() -> None:
    idea = Idea(
        "1",
        "Boots",
        "me",
        size="9.5",
        color="Black",
        quantity=2,
        price=120.0,
        priority="High",
        recurring=True,
    )
    assert idea_subline(idea, {}) == (
        ":orange-badge[High priority] · size 9.5 · Black · ×2 · $120 · every year"
    )
