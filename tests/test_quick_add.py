"""The floating "Add idea" button: any person, any page, no occasion needed."""

from datetime import date

import pytest
from streamlit.testing.v1 import AppTest

from gift_manager.config import get_settings
from gift_manager.domain.board import archived_by_occasion, idea_recipients
from gift_manager.models import ArchivedGift, Idea, Occasion, Person
from gift_manager.store.memory import demo_store
from gift_manager.ui.view import existing_ideas_line


def _app() -> None:
    import streamlit as st

    from gift_manager.ui.app import _quick_add_dialog

    # Always open: AppTest reruns the whole script, where a browser reruns only the dialog.
    _quick_add_dialog(st.session_state.store)


@pytest.fixture
def at() -> AppTest:
    at = AppTest.from_function(_app)
    at.session_state.store = demo_store(date(2026, 12, 1))
    return at.run()


def _submit(at: AppTest) -> AppTest:
    return next(b for b in at.button if b.label == "Add idea").click().run()


# Card-only (never on a gift board) and inactive (a group member) people both work.
@pytest.mark.parametrize("pid", ["p-patel", "p-mill-tom"])
def test_add_for_someone_not_on_any_gift_board(at: AppTest, pid: str) -> None:
    at.selectbox(key="quick-for").set_value(pid).run()
    assert any("isn't on a gift board" in c.value for c in at.caption)
    at.text_input(key="quick-title").input("  Tea sampler ")
    _submit(at)
    assert not at.exception
    added = next(i for i in at.session_state.store.list_ideas() if i.title == "Tea sampler")
    assert (added.recipient_id, added.occasion_id, added.year) == (pid, None, None)
    assert added.purchased is False


def test_needs_a_person_and_a_title(at: AppTest) -> None:
    before = len(at.session_state.store.list_ideas())
    at.text_input(key="quick-title").input("Tea sampler")
    _submit(at)
    assert at.error[0].value == "Pick who it's for."
    at.selectbox(key="quick-for").set_value("p-sam").run()
    at.text_input(key="quick-title").input(" ")
    _submit(at)
    assert at.error[0].value == "Type the gift idea."
    assert len(at.session_state.store.list_ideas()) == before


@pytest.fixture
def demo_mode(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GIFT_MANAGER_DEMO", "1")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_button_is_on_the_board(demo_mode: None) -> None:
    at = AppTest.from_file("../src/gift_manager/ui/app.py", default_timeout=30).run()
    assert not at.exception
    assert at.button(key="quickadd").label == "＋ Add idea"


def test_recipients_active_first_in_sort_order() -> None:
    rows = [
        Person("c", "Cy", active=False, sort_order=0),
        Person("b", "Bo"),
        Person("a", "Al", sort_order=2),
    ]
    assert [p.person_id for p in idea_recipients(rows)] == ["a", "b", "c"]


def test_existing_ideas_line() -> None:
    assert existing_ideas_line([Idea("1", "Pan", "p", purchased=True)]) == "No open ideas yet."
    rows = [Idea("1", "Old", "p", added_at="2025"), Idea("2", "New", "p", added_at="2026")]
    assert existing_ideas_line(rows) == "Already on the list: New · Old"
    assert existing_ideas_line(rows, limit=1) == "Already on the list: New · +1 more"


def _ideas_page_app() -> None:
    import streamlit as st

    from gift_manager.ui import app

    app._store = lambda: st.session_state.store
    app.ideas_page()


@pytest.fixture
def ideas_at(demo_mode: None) -> AppTest:
    at = AppTest.from_function(_ideas_page_app)
    store = demo_store(date(2026, 12, 1))
    # Tom is inactive and on no board; Sam has an idea saved for another occasion.
    store.upsert_idea(Idea("tom1", "Fly rod", "p-mill-tom"))
    store.upsert_idea(Idea("val1", "Chocolates", "p-sam", occasion_id="occ-val"))
    at.session_state.store = store
    return at.run()


def test_ideas_page_shows_everyone(ideas_at: AppTest) -> None:
    at = ideas_at
    assert not at.exception
    keys = {b.key for b in at.button}
    assert {"toggle-p-patel", "toggle-p-mill-tom", "toggle-p-sam"} <= keys
    assert "toggle-p-mill-ann" not in keys  # inactive with no ideas
    next(b for b in at.button if b.label == "Expand all").click().run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Fly rod" in text and "Chocolates" in text
    assert "Christmas 2026 · Bought" in text  # Sam's bought pan says what it was for
    assert not [c for c in at.checkbox if c.label == "Purchased"]


def test_ideas_page_edit_keeps_inactive_recipient(ideas_at: AppTest) -> None:
    at = ideas_at
    at.selectbox(key="ideas-person").set_value("p-mill-tom").run()
    at.button(key="toggle-p-mill-tom").click().run()
    at.button(key="editbtn-tom1").click().run()
    at.text_input(key="edit-tom1-title").input("Fly rod, 5 wt")
    next(b for b in at.button if b.label == "Save").click().run()
    assert not at.exception
    idea = at.session_state.store.ideas["tom1"]
    assert (idea.title, idea.recipient_id) == ("Fly rod, 5 wt", "p-mill-tom")


def test_archived_by_occasion_most_recent_first() -> None:
    sam = Person("s", "Sam", date(1989, 7, 12))
    occasions = [
        Occasion("x", "Christmas", "fixed", month=12, day=25),
        Occasion("b", "Birthday", "person_birthday"),
    ]
    rows = [
        ArchivedGift("1", "Mug", "s", "b", 2025),
        ArchivedGift("2", "Pan", "s", "x", 2024),
        ArchivedGift("3", "Hat", "s", "x", 2025),
        ArchivedGift("4", "Loose idea", "s"),
        ArchivedGift("5", "Undated year", "s", None, 2025),
        ArchivedGift("6", "Socks", "s", "x", None, date(2025, 12, 25)),
        ArchivedGift("7", "Someone else's", "m", "x", 2025),
    ]
    groups = archived_by_occasion(rows, sam, occasions)
    assert [g.label for g in groups] == [
        "Christmas 2025",
        "Birthday 2025",
        "2025",
        "Christmas 2024",
        "No occasion",
    ]
    assert {g.gift_id for g in groups[0].gifts} == {"3", "6"}


def test_ideas_page_archived_section(ideas_at: AppTest) -> None:
    at = ideas_at
    assert "Espresso grinder" not in " ".join(m.value for m in at.markdown)
    at.button(key="archtoggle-p-sam").click().run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert text.index("Christmas 2025") < text.index("Espresso grinder")
    assert text.index("Espresso grinder") < text.index("No occasion") < text.index("Bread maker")
    at.button(key="unarchive-g4").click().run()
    assert not at.exception
    assert "Bread maker" in [i.title for i in at.session_state.store.list_ideas()]


def test_history_moved_from_board_to_ideas_page(ideas_at: AppTest) -> None:
    board = AppTest.from_file("../src/gift_manager/ui/app.py", default_timeout=30).run()
    assert not board.exception
    assert "Gift history" not in [h.value for h in board.subheader]
    assert not [b for b in board.button if (b.key or "").startswith("unarchive-")]

    at = ideas_at
    at.session_state.store.append_archived_gifts([ArchivedGift("lost", "Vase", "")])
    at.run()
    assert at.button(key="unarchive-lost")
    assert at.text_input(key="hadd-what")
