from __future__ import annotations

from datetime import date

from gift_manager.models import ArchivedGift, Idea, Occasion, Person
from gift_manager.ui.view import (
    archived_row_html,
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


def test_stats_count_done_people_as_covered() -> None:
    stats = board_stats([ME, SAM, MOM], {}, done_ids={"mom"})
    assert (stats.covered, stats.to_cover) == (1, 2)


def test_header_countdown_without_any_birthdays() -> None:
    assert header_countdown(BDAY, [ME], year=2026, today=TODAY) == (
        "Add birthdays in Notion to see dates"
    )


def test_idea_peek_and_toggle_label() -> None:
    from gift_manager.ui.view import idea_peek, toggle_label

    ideas = [Idea(str(n), t, "p") for n, t in enumerate(["A", "B", "C", "D"])]
    assert idea_peek(ideas) == "A · B · C · …"
    assert idea_peek(ideas[:2]) == "A · B"
    assert idea_peek([Idea("x", "Pan", "p", True)]) == "Everything here is bought."
    assert idea_peek([]) == "No ideas yet."
    assert toggle_label(4, 0, False) == "Show 4 ideas ▾"
    assert toggle_label(1, 0, True) == "Hide 1 idea ▴"
    assert toggle_label(12, 4, False) == "Show 12 ideas + 4 bought ▾"
    assert toggle_label(0, 2, False) == "Show 2 bought ▾"
    assert toggle_label(0, 0, False) == "Add ideas ▾"


def test_stats_show_cards_sent_tile_only_when_tracked() -> None:
    from dataclasses import replace

    from gift_manager.ui.view import stats_html

    base = board_stats([SAM], {})
    assert "cards sent" not in stats_html(base)
    assert "1 / 3" in stats_html(replace(base, cards_sent=1, cards_total=3))


def test_archived_row_puts_gift_name_first() -> None:
    sam = Person("sam", "Sam")
    xmas = Occasion("x", "Christmas", "fixed", month=12, day=25)
    gift = ArchivedGift(
        "g",
        "2025 · Sam · Christmas",
        "sam",
        "x",
        2025,
        date(2025, 12, 25),
        "Grinder",
        True,
        archived_at="2026-01-02T09:00:00Z",
    )
    out = archived_row_html(gift, {"sam": sam}, {"x": xmas})
    assert out.index("Grinder") < out.index("Sam")
    assert "For Sam · Christmas 2025 · Given Dec 25, 2025 · Archived Jan 2, 2026" in out


def test_person_subline_and_row() -> None:
    from gift_manager.ui.view import person_row_html, person_subline

    occ = {"x": XMAS, "b": BDAY}
    ppl = {"mom": MOM, "sam": SAM}
    carded = Person("ann", "Ann", None, (), card_occasion_ids=("x",))
    assert person_subline(SAM, occ, ppl) == "🎂 Jul 12 · Gifts: Christmas, Birthday"
    assert person_subline(carded, occ, ppl) == "No gift occasions · Cards: Christmas"
    assert person_subline(GRP, occ, ppl) == "Gifts: Christmas · Group: Mom, Sam"
    assert "You" in person_subline(ME, occ, ppl)
    gone = Person("x", "Old <friend>", active=False)
    row = person_row_html(gone, "")
    assert "Inactive" in row and "&lt;friend&gt;" in row


def test_memory_store_upsert_person() -> None:
    from gift_manager.store.memory import MemoryGiftStore

    store = MemoryGiftStore(people=[SAM])
    store.upsert_person(Person("sam", "Samuel"))
    added = store.upsert_person(Person("", "Kim"))
    assert [p.name for p in store.list_people()] == ["Samuel", "Kim"] and added.person_id


def test_cards_only_occasion_shows_no_gift_stats() -> None:
    from gift_manager.ui.view import Stats, stats_html

    out = stats_html(Stats(0, 0, 0, 0, 0, cards_sent=0, cards_total=2))
    assert "gift" not in out and "0 / 2" in out
