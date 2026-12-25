"""The floating "Add idea" button: any person, any page, no occasion needed."""

from datetime import date

import pytest
from streamlit.testing.v1 import AppTest

from gift_manager.config import get_settings
from gift_manager.domain.board import idea_recipients
from gift_manager.models import Idea, Person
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
