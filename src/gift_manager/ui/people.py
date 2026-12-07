"""People page: add and edit People rows (writes back to Notion)."""

from __future__ import annotations

from dataclasses import replace
from datetime import date

import streamlit as st

from gift_manager.models import Occasion, Person
from gift_manager.store.base import GiftStore
from gift_manager.ui.view import person_row_html, person_subline


def _sort_key(person: Person) -> tuple:
    return (not person.active, person.sort_order is None, person.sort_order or 0, person.name)


def _occasion_multi(
    label: str, occasions: list[Occasion], current: tuple[str, ...], key: str, help_text: str
) -> list[str]:
    by_id = {o.occasion_id: o for o in occasions}
    return st.multiselect(
        label,
        list(by_id),
        default=[oid for oid in current if oid in by_id],
        format_func=lambda oid: by_id[oid].name,
        key=key,
        help=help_text,
        placeholder="None",
    )


def _person_fields(
    key: str, person: Person | None, *, occasions: list[Occasion], people: list[Person]
) -> Person:
    """Every editable People column, two per row (stacks on phones). Returns the edited row."""
    p = person or Person(person_id="", name="")
    name = st.text_input("Name", value=p.name, key=f"{key}-name")
    row = st.columns(2)
    with row[0]:
        gifts = _occasion_multi(
            "Gift occasions",
            occasions,
            p.occasion_ids,
            f"{key}-gifts",
            "Occasions you buy them a gift for. They get a card on that board.",
        )
    with row[1]:
        cards = _occasion_multi(
            "Card occasions",
            occasions,
            p.card_occasion_ids,
            f"{key}-cards",
            "Occasions they get a card for. Without a gift too, they show in the Card only list.",
        )
    row = st.columns(2)
    with row[0]:
        birthday = st.date_input(
            "Birthday",
            value=p.birthday,
            min_value=date(1900, 1, 1),
            max_value=date(2100, 12, 31),
            format="MM/DD/YYYY",
            key=f"{key}-bday",
        )
    with row[1]:
        sort_order = st.number_input(
            "Sort order",
            value=p.sort_order,
            step=1,
            key=f"{key}-sort",
            help="Order on the board (lowest first). Leave empty to sort by name.",
            placeholder="None",
        )
    row = st.columns(2)
    with row[0]:
        active = st.checkbox("Active", value=p.active, key=f"{key}-active")
        askable = st.checkbox(
            "Askable for wish list",
            value=p.askable_for_wish_list,
            key=f"{key}-askable",
            help="Can be picked under “Ask from” on gift ideas.",
        )
    with row[1]:
        is_self = st.checkbox("This is me", value=p.is_self, key=f"{key}-self")
        is_group = st.checkbox("Is group", value=p.is_group, key=f"{key}-group")
    others = {
        o.person_id: o
        for o in people
        if o.person_id != p.person_id and (not o.is_group or o.person_id in p.member_ids)
    }
    members = st.multiselect(
        "Members (for groups)",
        list(others),
        default=[m for m in p.member_ids if m in others],
        format_func=lambda pid: others[pid].name,
        key=f"{key}-members",
        placeholder="Who's in this group",
        help="Only saved when Is group is ticked.",
    )
    return replace(
        p,
        name=name.strip(),
        birthday=birthday if isinstance(birthday, date) else None,
        occasion_ids=tuple(gifts),
        card_occasion_ids=tuple(cards),
        sort_order=None if sort_order is None else int(sort_order),
        active=active,
        is_self=is_self,
        askable_for_wish_list=askable,
        is_group=is_group,
        member_ids=tuple(members) if is_group else (),
    )


def _edit_panel(person: Person, *, store: GiftStore, occasions, people) -> None:
    key = f"pedit-{person.person_id}"
    with st.container(border=True, key=f"ppanel-{person.person_id}"), st.form(key, border=False):
        edited = _person_fields(key, person, occasions=occasions, people=people)
        with st.container(horizontal=True, horizontal_alignment="right"):
            cancel = st.form_submit_button("Cancel", width="content")
            save = st.form_submit_button("Save", type="primary", width="content")
    if cancel:
        st.session_state.pop("editing_person", None)
        st.rerun()
    if save:
        if not edited.name:
            st.error("Name can't be empty.")
            return
        try:
            store.upsert_person(edited)
        except Exception as exc:  # noqa: BLE001
            st.error(f"Couldn't save to Notion: {exc}")
            return
        st.session_state.pop("editing_person", None)
        st.toast(f"Saved {edited.name}.")
        st.rerun()


def _add_form(store: GiftStore, *, occasions, people) -> None:
    with st.expander("＋ Add a person"), st.form("padd", clear_on_submit=True, border=False):
        new = _person_fields("padd", None, occasions=occasions, people=people)
        submitted = st.form_submit_button("Add", type="primary")
    if submitted:
        if not new.name:
            st.error("Name can't be empty.")
            return
        store.upsert_person(new)
        st.toast(f"Added {new.name}.")
        st.rerun()


def people_page(store: GiftStore) -> None:
    st.title("👥 People")
    try:
        people = store.list_people(active_only=False)
        occasions = store.list_occasions(active_only=False)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Couldn't load from Notion: {exc}")
        st.stop()
    st.caption(
        "Who's on each board. Changes save straight to Notion. Untick Active to hide someone "
        "without losing their history."
    )
    _add_form(store, occasions=occasions, people=people)
    show_inactive = st.toggle("Show inactive", value=False, key="people-inactive")
    occ_by_id = {o.occasion_id: o for o in occasions}
    people_by_id = {p.person_id: p for p in people}
    shown = sorted((p for p in people if p.active or show_inactive), key=_sort_key)
    if not shown:
        st.caption("Nobody here yet. Add someone above.")
        return
    editing = st.session_state.get("editing_person")
    with st.container(border=True, key="peoplelist"):
        for person in shown:
            pid = person.person_id
            with st.container(
                horizontal=True,
                wrap=False,
                vertical_alignment="center",
                key=f"personrow-{pid}",
            ):
                st.markdown(
                    person_row_html(person, person_subline(person, occ_by_id, people_by_id)),
                    unsafe_allow_html=True,
                    width="stretch",
                )
                if st.button(
                    ":material/edit:",
                    key=f"peditbtn-{pid}",
                    help=f"Edit {person.name}",
                    type="tertiary",
                    width="content",
                ):
                    st.session_state["editing_person"] = None if editing == pid else pid
                    st.rerun()
            if editing == pid:
                _edit_panel(person, store=store, occasions=occasions, people=people)
