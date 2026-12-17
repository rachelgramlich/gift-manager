from __future__ import annotations

from dataclasses import replace
from datetime import date

from gift_manager.domain.board import (
    archive_idea,
    board_ideas,
    plan_season_closes,
    recipients_for_occasion,
    run_season_closes,
    set_purchased,
    shows_ask_from,
    sort_archived,
    unarchive_gift,
)
from gift_manager.models import ArchivedGift, Idea, Occasion, Person
from gift_manager.store.memory import MemoryGiftStore, demo_store

XMAS = Occasion("x", "Christmas", "fixed", month=12, day=25)
BDAY = Occasion("b", "Birthday", "person_birthday")
SAM = Person("sam", "Sam", date(1990, 7, 12), ("x", "b"), sort_order=2)
ANN = Person("ann", "Ann", None, ("x",), sort_order=1)
ZED = Person("zed", "Zed", None, ("x",))
OFF = Person("off", "Off", None, ("x",), active=False)
NOX = Person("nox", "Nox", None, ("b",))


def test_fixed_holiday_uses_manual_sort_order() -> None:
    names = [p.name for p in recipients_for_occasion([ZED, SAM, OFF, ANN, NOX], XMAS)]
    assert names == ["Ann", "Sam", "Zed"]


def test_birthdays_sort_by_date_then_manual_order() -> None:
    people = [
        Person("dec", "Dec", date(1980, 12, 1), ("b",), sort_order=1),
        Person("mar2", "Mar B", date(1995, 3, 9), ("b",), sort_order=5),
        Person("mar1", "Mar A", date(1970, 3, 9), ("b",), sort_order=2),
        Person("jan", "Jan", date(2001, 1, 20), ("b",), sort_order=9),
        Person("none", "Nobday", None, ("b",), sort_order=0),
    ]
    names = [p.name for p in recipients_for_occasion(people, BDAY)]
    assert names == ["Jan", "Mar A", "Mar B", "Dec", "Nobday"]


def test_board_shows_open_ideas_and_this_seasons_purchases() -> None:
    ideas = [
        Idea("1", "Pan", "sam", True, "x", 2026),
        Idea("2", "Book", "sam"),
        Idea("3", "Old gift", "sam", True, "x", 2025),
        Idea("4", "Bday gift", "sam", True, "b", 2026),
        Idea("5", "Orphan", ""),
    ]
    grouped = board_ideas(ideas, occasion_id="x", year=2026)
    assert [i.title for i in grouped["sam"]] == ["Book", "Pan"]
    assert "" not in grouped


def test_set_purchased_tags_and_clears_occasion() -> None:
    idea = Idea("1", "Pan", "sam")
    bought = set_purchased(idea, purchased=True, occasion_id="x", year=2026)
    assert (bought.purchased, bought.occasion_id, bought.year) == (True, "x", 2026)
    undone = set_purchased(bought, purchased=False, occasion_id="x", year=2026)
    assert (undone.purchased, undone.occasion_id, undone.year) == (False, None, None)


def test_close_archives_only_past_purchases() -> None:
    ideas = [
        Idea("past", "Pan", "sam", True, "x", 2025, notes="n"),
        Idea("future", "Socks", "sam", True, "x", 2026),
        Idea("open", "Book", "sam"),
        Idea("bday", "Hat", "sam", True, "b", 2026),
    ]
    plan = plan_season_closes(
        ideas=ideas, people=[SAM], occasions=[XMAS, BDAY], today=date(2026, 11, 29)
    )
    assert sorted(plan.removed_idea_ids) == ["bday", "past"]
    pan = next(g for g in plan.archived if g.what == "Pan")
    assert pan.given_on == date(2025, 12, 25)
    assert pan.purchased and pan.notes == "n"
    assert pan.name == "Pan" and pan.what == "Pan"


def test_undated_group_purchase_closes_after_year_end() -> None:
    group = Person("g", "Smiths", None, ("b",), is_group=True)
    idea = Idea("1", "Game", "g", True, "b", 2025)
    plan = plan_season_closes(
        ideas=[idea], people=[group], occasions=[BDAY], today=date(2026, 1, 2)
    )
    assert plan.removed_idea_ids == ["1"]
    assert plan.archived[0].given_on == date(2026, 1, 2)


def test_run_season_closes_moves_rows_in_store() -> None:
    store = MemoryGiftStore(
        occasions=[XMAS],
        people=[SAM],
        ideas=[Idea("a", "Pan", "sam", True, "x", 2025), Idea("b", "Book", "sam")],
    )
    assert run_season_closes(store, today=date(2026, 1, 1)) == 1
    assert [i.idea_id for i in store.list_ideas()] == ["b"]
    assert [g.what for g in store.list_archived_gifts()] == ["Pan"]
    assert run_season_closes(store, today=date(2026, 1, 1)) == 0


def test_manual_archive_keeps_unpurchased_flag() -> None:
    store = MemoryGiftStore(occasions=[XMAS], people=[SAM], ideas=[Idea("a", "Meh", "sam")])
    archive_idea(store, store.list_ideas()[0], people=[SAM], occasions=[XMAS])
    assert store.list_ideas() == []
    gift = store.list_archived_gifts(recipient_id="sam")[0]
    assert not gift.purchased and gift.what == "Meh" and gift.given_on is None


def test_demo_store_has_open_christmas_board() -> None:
    today = date(2026, 11, 29)
    store = demo_store(today)
    assert run_season_closes(store, today=today) == 0
    xmas = next(o for o in store.list_occasions() if o.name == "Christmas")
    recipients = recipients_for_occasion(store.list_people(), xmas)
    assert recipients[0].is_self and any(r.is_group for r in recipients)


def test_tagged_open_ideas_only_show_on_their_occasion() -> None:
    ideas = [
        Idea("1", "Zebra mug", "sam"),
        Idea("2", "Xmas only", "sam", occasion_id="x"),
        Idea("3", "Bday only", "sam", occasion_id="b"),
        Idea("4", "Big one", "sam"),
        Idea("5", "Next year", "sam", occasion_id="x", year=2027),
    ]
    xmas = [i.title for i in board_ideas(ideas, occasion_id="x", year=2026)["sam"]]
    assert xmas == ["Big one", "Xmas only", "Zebra mug"]
    bday = [i.title for i in board_ideas(ideas, occasion_id="b", year=2026)["sam"]]
    assert bday == ["Bday only", "Big one", "Zebra mug"]


def test_archive_copies_link_and_ask_from() -> None:
    idea = Idea(
        "a",
        "Boots",
        "sam",
        True,
        "x",
        2025,
        link="https://l",
        notes="n",
        ask_from_person_ids=("zed",),
    )
    (gift,) = plan_season_closes(
        ideas=[idea], people=[SAM], occasions=[XMAS], today=date(2026, 1, 1)
    ).archived
    assert (gift.link, gift.ask_from_person_ids, gift.notes) == ("https://l", ("zed",), "n")


def test_done_is_per_occasion_and_year_and_keeps_ideas() -> None:
    from gift_manager.domain.board import done_label, is_done, set_done

    store = MemoryGiftStore(occasions=[XMAS], people=[SAM], ideas=[Idea("a", "Book", "sam")])
    set_done(store, SAM, XMAS, 2026, True)
    sam = store.list_people()[0]
    assert sam.done_for == ("Christmas 2026",) and done_label(XMAS, 2026) == "Christmas 2026"
    assert is_done(sam, XMAS, 2026) and not is_done(sam, XMAS, 2027)
    assert not is_done(sam, BDAY, 2026)
    assert [i.title for i in store.list_ideas()] == ["Book"]
    set_done(store, sam, XMAS, 2026, False)
    assert store.list_people()[0].done_for == ()


def test_holiday_moves_on_when_everyone_is_done_or_marked_done_or_past() -> None:
    from gift_manager.domain.board import everyone_done, next_occasion_index, set_closed, set_done

    val = Occasion("v", "Valentine's Day", "fixed", month=2, day=14)
    me = Person("me", "Me", None, ("x", "v"), is_self=True)
    sam = Person("sam", "Sam", None, ("x", "v"))
    store = MemoryGiftStore(occasions=[XMAS, val], people=[me, sam])
    today = date(2026, 12, 17)

    def nxt() -> int:
        return next_occasion_index(store.list_occasions(), store.list_people(), today)

    assert nxt() == 0
    set_done(store, me, XMAS, 2026, True)
    assert nxt() == 0  # Sam still open
    set_done(store, store.list_people()[1], XMAS, 2026, True)
    assert everyone_done(store.list_people(), XMAS, 2026) and nxt() == 1  # closes itself
    set_done(store, store.list_people()[1], XMAS, 2026, False)
    assert nxt() == 0
    set_closed(store, store.list_occasions()[0], 2026, True)  # holiday marked done by hand
    assert store.list_occasions()[0].closed_for == ("2026",) and nxt() == 1
    set_closed(store, store.list_occasions()[0], 2026, False)
    assert nxt() == 0
    assert next_occasion_index(store.list_occasions(), store.list_people(), date(2026, 12, 26)) == 1


def test_birthdays_go_by_the_next_birthday_and_skip_ticked_people() -> None:
    from gift_manager.domain.board import next_occasion_index, set_done

    val = Occasion("v", "Valentine's Day", "fixed", month=2, day=14)
    mom = Person("mom", "Mom", date(1960, 12, 30), ("b", "v"))
    joe = Person("joe", "Joe", date(1990, 3, 1), ("b",))
    store = MemoryGiftStore(occasions=[BDAY, val], people=[mom, joe])
    today = date(2026, 12, 17)

    def nxt() -> int:
        return next_occasion_index(store.list_occasions(), store.list_people(), today)

    assert nxt() == 0  # Mom on Dec 30 comes before Valentine's
    set_done(store, mom, BDAY, 2026, True)
    assert nxt() == 1  # Mom done: Valentine's (Feb 14) beats Joe (Mar 1)
    assert next_occasion_index([BDAY, val], [mom, joe], date(2027, 2, 20)) == 0


def test_card_only_list_excludes_gift_recipients_and_sorts_birthdays_by_date() -> None:
    from gift_manager.domain.board import card_only_for_occasion

    rick = Person("rick", "Rick", date(1960, 12, 28), (), 5, card_occasion_ids=("b", "x"))
    joe = Person("joe", "Joe", date(1940, 12, 4), (), 9, card_occasion_ids=("b",))
    emma = Person("emma", "Emma", date(1995, 12, 12), ("x",), 1, card_occasion_ids=("b",))
    both = Person("mom", "Mom", date(1960, 12, 30), ("x", "b"), 2, card_occasion_ids=("x", "b"))
    off = Person("off", "Off", None, (), 3, card_occasion_ids=("x",), active=False)
    people = [rick, joe, emma, both, off]
    assert [p.name for p in card_only_for_occasion(people, BDAY)] == ["Joe", "Emma", "Rick"]
    assert [p.name for p in card_only_for_occasion(people, XMAS)] == ["Rick"]
    assert [p.name for p in recipients_for_occasion(people, XMAS)] == ["Emma", "Mom"]


def test_card_sent_tag_is_separate_from_done() -> None:
    from gift_manager.domain.board import (
        card_label,
        gets_card,
        is_card_sent,
        is_done,
        set_card_sent,
        set_done,
    )

    mom = Person("mom", "Mom", None, ("x",), card_occasion_ids=("x",))
    store = MemoryGiftStore(occasions=[XMAS], people=[mom])
    assert gets_card(mom, XMAS) and not gets_card(SAM, XMAS)
    set_card_sent(store, mom, XMAS, 2026, True)
    mom = store.list_people()[0]
    assert card_label(XMAS, 2026) == "Christmas 2026 card"
    assert is_card_sent(mom, XMAS, 2026) and not is_done(mom, XMAS, 2026)
    set_done(store, mom, XMAS, 2026, True)
    mom = store.list_people()[0]
    assert set(mom.done_for) == {"Christmas 2026", "Christmas 2026 card"}
    set_card_sent(store, mom, XMAS, 2026, False)
    mom = store.list_people()[0]
    assert mom.done_for == ("Christmas 2026",)


def test_ideas_newest_added_first_within_open_and_bought() -> None:
    def idea(i: str, at: str, bought: bool = False) -> Idea:
        return Idea(i, i, "ann", purchased=bought, added_at=at)

    ideas = [
        idea("old", "2026-01-01T00:00:00Z"),
        idea("new", "2026-06-01T00:00:00Z"),
        idea("b-old", "2026-02-01T00:00:00Z", True),
        idea("b-new", "2026-03-01T00:00:00Z", True),
    ]
    rows = board_ideas(ideas, occasion_id="x", year=2026)["ann"]
    assert [i.idea_id for i in rows] == ["new", "old", "b-new", "b-old"]


def test_ask_from_only_shows_on_me_and_my_groups() -> None:
    me = Person("me", "Me", is_self=True)
    other = Person("o", "Other")
    mine = Person("g1", "Family", is_group=True, member_ids=("me", "o"))
    theirs = Person("g2", "Friends", is_group=True, member_ids=("o",))
    people = [me, other, mine, theirs]
    assert [shows_ask_from(p, people) for p in people] == [True, False, True, False]


def test_archived_sorted_newest_archived_first() -> None:
    rows = [
        ArchivedGift(
            "a", "Old", "sam", given_on=date(2025, 12, 25), archived_at="2026-01-02T09:00"
        ),
        ArchivedGift("b", "New", "sam", archived_at="2026-12-01T09:00"),
        ArchivedGift("c", "No time, recent", "sam", given_on=date(2024, 5, 1)),
        ArchivedGift("d", "No time, older", "sam", given_on=date(2023, 5, 1)),
    ]
    assert [g.gift_id for g in sort_archived(rows)] == ["b", "a", "c", "d"]


def test_unarchive_moves_gift_back_to_ideas() -> None:
    gift = ArchivedGift(
        "g1", "Bread maker", "sam", what="Bread maker", notes="n", link="https://x.test"
    )
    store = MemoryGiftStore(people=[SAM], occasions=[XMAS], archived=[gift])
    idea = unarchive_gift(store, gift, people=[SAM], occasions=[XMAS], today=date(2026, 12, 6))
    assert store.archived == []
    assert list(store.ideas.values()) == [idea]
    assert (idea.title, idea.recipient_id, idea.notes, idea.link) == (
        "Bread maker",
        "sam",
        "n",
        "https://x.test",
    )
    assert not idea.purchased


def test_unarchive_keeps_bought_gift_for_open_season() -> None:
    gift = ArchivedGift("g1", "Pan", "sam", "x", 2026, None, "Pan", True)
    store = MemoryGiftStore(people=[SAM], occasions=[XMAS], archived=[gift])
    idea = unarchive_gift(store, gift, people=[SAM], occasions=[XMAS], today=date(2026, 12, 6))
    assert (idea.purchased, idea.occasion_id, idea.year) == (True, "x", 2026)


def test_unarchive_past_bought_gift_comes_back_open_so_it_is_not_reclosed() -> None:
    gift = ArchivedGift("g1", "Pan", "sam", "x", 2025, date(2025, 12, 25), "Pan", True)
    store = MemoryGiftStore(people=[SAM], occasions=[XMAS], archived=[gift])
    idea = unarchive_gift(store, gift, people=[SAM], occasions=[XMAS], today=date(2026, 12, 6))
    assert (idea.purchased, idea.occasion_id, idea.year) == (False, None, None)
    assert run_season_closes(store, today=date(2026, 12, 6)) == 0


def test_upcoming_lists_holidays_and_each_birthday_in_the_next_60_days() -> None:
    from gift_manager.domain.board import upcoming_occasions

    val = Occasion("v", "Valentine's Day", "fixed", month=2, day=14)
    easter = Occasion("e", "Easter", "fixed", month=4, day=5)
    mom = Person("mom", "Mom", date(1960, 12, 30), ("x", "b"))
    dad = Person("dad", "Dad", date(1958, 4, 18), ("x", "b"))
    me = Person("me", "Me", date(1990, 1, 20), ("b", "v"), is_self=True)
    rick = Person("rick", "Rick", date(1962, 12, 28), (), card_occasion_ids=("b",))
    tiles = upcoming_occasions([XMAS, BDAY, val, easter], [mom, dad, me, rick], date(2026, 12, 17))
    assert [(t.title, t.when) for t in tiles] == [
        ("Christmas", date(2026, 12, 25)),
        ("Rick's birthday", date(2026, 12, 28)),
        ("Mom's birthday", date(2026, 12, 30)),
        ("My birthday", date(2027, 1, 20)),
        ("Valentine's Day", date(2027, 2, 14)),
    ]
    assert tiles[0].total == 2 and tiles[1].total == 0


def test_upcoming_finished_tiles_go_last() -> None:
    from gift_manager.domain.board import upcoming_occasions

    mom = Person("mom", "Mom", date(1960, 12, 30), ("x", "b"), done_for=("Birthday 2026",))
    sam = Person("sam", "Sam", None, ("x",), done_for=("Christmas 2026",))
    tiles = upcoming_occasions([XMAS, BDAY], [mom, sam], date(2026, 12, 17))
    assert [(t.title, t.finished) for t in tiles] == [
        ("Christmas", False),
        ("Mom's birthday", True),
    ]
    mom = Person("mom", "Mom", date(1960, 12, 30), ("x", "b"), done_for=("Christmas 2026",))
    tiles = upcoming_occasions([XMAS, BDAY], [mom, sam], date(2026, 12, 17))
    assert [(t.title, t.finished) for t in tiles] == [
        ("Mom's birthday", False),
        ("Christmas", True),
    ]
    closed = Occasion("x", "Christmas", "fixed", month=12, day=25, closed_for=("2026",))
    tiles = upcoming_occasions([closed], [Person("ann", "Ann", None, ("x",))], date(2026, 12, 17))
    assert tiles[0].finished


def test_a_missing_card_keeps_the_occasion_open() -> None:
    from gift_manager.domain.board import next_occasion_index, upcoming_occasions

    today = date(2026, 12, 17)
    val = Occasion("v", "Valentine's Day", "fixed", month=2, day=14)
    mom = Person("mom", "Mom", None, ("x",), card_occasion_ids=("x",), done_for=("Christmas 2026",))
    pat = Person("pat", "Mrs. Patel", None, (), card_occasion_ids=("x",))
    sam = Person("sam", "Sam", None, ("v",))
    people = [mom, pat, sam]
    assert next_occasion_index([XMAS, val], people, today) == 0
    assert not upcoming_occasions([XMAS], people, today)[0].finished
    mom = replace(mom, done_for=("Christmas 2026", "Christmas 2026 card"))
    assert next_occasion_index([XMAS, val], [mom, pat, sam], today) == 0
    pat = replace(pat, done_for=("Christmas 2026 card",))
    assert next_occasion_index([XMAS, val], [mom, pat, sam], today) == 1
    assert upcoming_occasions([XMAS], [mom, pat, sam], today)[0].finished


def test_birthdays_come_back_every_year() -> None:
    from gift_manager.domain.board import upcoming_occasions

    dad = Person("dad", "Dad", date(1958, 1, 18), ("b",), done_for=("Birthday 2026",))
    tiles = upcoming_occasions([BDAY], [dad], date(2026, 12, 17))
    assert [(t.title, t.year, t.when, t.finished) for t in tiles] == [
        ("Dad's birthday", 2027, date(2027, 1, 18), False)
    ]
    tiles = upcoming_occasions([BDAY], [dad], date(2027, 12, 17))
    assert [(t.year, t.finished) for t in tiles] == [(2028, False)]
