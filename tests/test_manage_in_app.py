"""Occasions and gift history: editable in the app, not only in Notion."""

from __future__ import annotations

from streamlit.testing.v1 import AppTest

from gift_manager.models import Occasion
from gift_manager.store.cached import CachedGiftStore
from gift_manager.store.memory import MemoryGiftStore
from gift_manager.ui.occasions import occasion_date_error, occasion_when


def test_occasion_when_and_date_checks() -> None:
    xmas = Occasion("o1", "Christmas", "fixed", month=12, day=25)
    bday = Occasion("o2", "Birthday", "person_birthday")
    assert occasion_when(xmas) == "Dec 25"
    assert occasion_when(bday) == "Each person's birthday"
    assert occasion_when(Occasion("o3", "New", "fixed")) == "No date yet"
    assert occasion_date_error(xmas) is None
    assert occasion_date_error(bday) is None
    assert "month and day" in occasion_date_error(Occasion("o3", "New", "fixed", month=2))
    assert "no day 30" in occasion_date_error(Occasion("o3", "New", "fixed", month=2, day=30))


def test_cached_store_clears_on_new_writes() -> None:
    inner = MemoryGiftStore(occasions=[Occasion("o1", "Christmas", "fixed", 12, 25)])
    store = CachedGiftStore(inner)
    assert len(store.list_occasions()) == 1
    store.upsert_occasion(Occasion("", "Diwali", "fixed", 11, 1))
    assert len(store.list_occasions()) == 2


def _occasions_app() -> None:
    import streamlit as st

    from gift_manager.models import Occasion
    from gift_manager.store.memory import MemoryGiftStore
    from gift_manager.ui.occasions import occasions_page

    if "store" not in st.session_state:
        st.session_state.store = MemoryGiftStore(
            occasions=[Occasion("o1", "Christmas", "fixed", month=12, day=25)]
        )
    occasions_page(st.session_state.store)


def test_occasions_page_adds_and_edits() -> None:
    at = AppTest.from_function(_occasions_app).run()
    assert not at.exception
    at.text_input(key="oadd-name").input("Valentine's Day")
    at.selectbox(key="oadd-month").set_value(2)
    at.number_input(key="oadd-day").set_value(14)
    next(b for b in at.button if b.label == "Add").click().run()
    assert not at.exception
    store = at.session_state.store
    added = next(o for o in store.occasions if o.name == "Valentine's Day")
    assert (added.month, added.day, added.date_source) == (2, 14, "fixed")

    at.button(key="oeditbtn-o1").click().run()
    at.checkbox(key="oedit-o1-active").uncheck()
    next(b for b in at.button if b.label == "Save").click().run()
    assert not at.exception
    assert next(o for o in store.occasions if o.occasion_id == "o1").active is False


def _history_app() -> None:
    import streamlit as st

    from gift_manager.models import ArchivedGift, Occasion, Person
    from gift_manager.store.memory import MemoryGiftStore
    from gift_manager.ui.history import gift_history_editor

    if "store" not in st.session_state:
        st.session_state.store = MemoryGiftStore(
            occasions=[Occasion("o1", "Christmas", "fixed", month=12, day=25)],
            people=[Person("p1", "Sam"), Person("p2", "Mom")],
            archived=[ArchivedGift("g1", "Scarf", "p1", "o1", 2024, what="Scarf", purchased=True)],
        )
    store = st.session_state.store
    people, occasions = store.list_people(), store.list_occasions()
    gift_history_editor(store, None, people=people, occasions=occasions)
    for gift in store.list_archived_gifts():
        gift_history_editor(store, gift, people=people, occasions=occasions)


def test_history_add_edit_delete() -> None:
    at = AppTest.from_function(_history_app).run()
    assert not at.exception
    store = at.session_state.store

    at.text_input(key="hedit-g1-what").input("Wool scarf")
    at.number_input(key="hedit-g1-year").set_value(2025)
    at.selectbox(key="hedit-g1-for").set_value("p2")
    next(b for b in at.button if b.label == "Save").click().run()
    assert not at.exception
    g1 = store.archived[0]
    assert (g1.what, g1.year, g1.recipient_id) == ("Wool scarf", 2025, "p2")

    at.text_input(key="hadd-what").input("Book")
    at.multiselect(key="hadd-from").select("p1")
    next(b for b in at.button if b.label == "Add").click().run()
    assert not at.exception
    book = next(g for g in store.archived if g.what == "Book")
    assert book.from_person_ids == ("p1",)

    next(b for b in at.button if b.label == "Delete").click().run()
    assert not at.exception
    assert [g.what for g in store.archived] == ["Book"]
