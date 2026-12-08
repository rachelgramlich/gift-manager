"""Occasions page: add and edit Occasions rows (writes back to Notion)."""

from __future__ import annotations

import calendar
import html
from dataclasses import replace

import streamlit as st

from gift_manager.models import Occasion
from gift_manager.store.base import GiftStore

DATE_SOURCES = ("fixed", "person_birthday")
DATE_SOURCE_LABELS = {
    "fixed": "Same date every year",
    "person_birthday": "Each person's birthday",
}


def occasion_when(occasion: Occasion) -> str:
    """Short date line for the list: "Dec 25", "Each person's birthday", or "No date yet"."""
    if occasion.date_source == "person_birthday":
        return DATE_SOURCE_LABELS["person_birthday"]
    if occasion.month and occasion.day:
        return f"{calendar.month_abbr[occasion.month]} {occasion.day}"
    return "No date yet"


def occasion_date_error(occasion: Occasion) -> str | None:
    """Why a fixed-date occasion can't be saved, or None when it's fine."""
    if occasion.date_source != "fixed":
        return None
    if not occasion.month or not occasion.day:
        return "Pick a month and day for a fixed-date occasion."
    if occasion.day > calendar.monthrange(2024, occasion.month)[1]:  # leap year allows Feb 29
        return f"{calendar.month_name[occasion.month]} has no day {occasion.day}."
    return None


def _occasion_fields(key: str, occasion: Occasion | None) -> Occasion:
    o = occasion or Occasion(occasion_id="", name="", date_source="fixed")
    name = st.text_input("Occasion", value=o.name, key=f"{key}-name")
    source = st.radio(
        "Date",
        DATE_SOURCES,
        index=DATE_SOURCES.index(o.date_source) if o.date_source in DATE_SOURCES else 0,
        format_func=DATE_SOURCE_LABELS.__getitem__,
        horizontal=True,
        key=f"{key}-source",
    )
    row = st.columns(2)
    with row[0]:
        month = st.selectbox(
            "Month",
            [None, *range(1, 13)],
            index=o.month if o.month else 0,
            format_func=lambda m: calendar.month_name[m] if m else "—",
            key=f"{key}-month",
            help="Only used for “Same date every year”.",
        )
    with row[1]:
        day = st.number_input(
            "Day",
            min_value=1,
            max_value=31,
            value=o.day,
            step=1,
            key=f"{key}-day",
            placeholder="—",
            help="Only used for “Same date every year”.",
        )
    notes = st.text_input("Notes", value=o.notes, key=f"{key}-notes")
    active = st.checkbox(
        "Active", value=o.active, key=f"{key}-active", help="Inactive occasions leave the board."
    )
    return replace(
        o,
        name=name.strip(),
        date_source=source,
        month=month,
        day=None if day is None else int(day),
        notes=notes.strip(),
        active=active,
    )


def _validate(occasion: Occasion) -> str | None:
    if not occasion.name:
        return "Occasion name can't be empty."
    return occasion_date_error(occasion)


def _save(store: GiftStore, occasion: Occasion, *, verb: str) -> bool:
    error = _validate(occasion)
    if error:
        st.error(error)
        return False
    try:
        store.upsert_occasion(occasion)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Couldn't save to Notion: {exc}")
        return False
    st.toast(f"{verb} {occasion.name}.")
    return True


def _edit_panel(occasion: Occasion, *, store: GiftStore) -> None:
    key = f"oedit-{occasion.occasion_id}"
    with (
        st.container(border=True, key=f"opanel-{occasion.occasion_id}"),
        st.form(key, border=False),
    ):
        edited = _occasion_fields(key, occasion)
        with st.container(horizontal=True, horizontal_alignment="right"):
            cancel = st.form_submit_button("Cancel", width="content")
            save = st.form_submit_button("Save", type="primary", width="content")
    if cancel:
        st.session_state.pop("editing_occasion", None)
        st.rerun()
    if save and _save(store, edited, verb="Saved"):
        st.session_state.pop("editing_occasion", None)
        st.rerun()


def _add_form(store: GiftStore) -> None:
    with st.expander("＋ Add an occasion"), st.form("oadd", clear_on_submit=True, border=False):
        new = _occasion_fields("oadd", None)
        submitted = st.form_submit_button("Add", type="primary")
    if submitted and _save(store, new, verb="Added"):
        st.rerun()


def occasions_page(store: GiftStore) -> None:
    st.title("📅 Occasions")
    try:
        occasions = store.list_occasions(active_only=False)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Couldn't load from Notion: {exc}")
        st.stop()
    st.caption(
        "The holidays and events you shop for. Changes save straight to Notion. Untick Active "
        "to take one off the board without losing its history."
    )
    _add_form(store)
    show_inactive = st.toggle("Show inactive", value=False, key="occasions-inactive")
    shown = sorted(
        (o for o in occasions if o.active or show_inactive),
        key=lambda o: (not o.active, o.month or 13, o.day or 0, o.name),
    )
    if not shown:
        st.caption("No occasions yet. Add one above.")
        return
    editing = st.session_state.get("editing_occasion")
    with st.container(border=True, key="occasionlist"):
        for occ in shown:
            oid = occ.occasion_id
            with st.container(
                horizontal=True, wrap=False, vertical_alignment="center", key=f"occrow-{oid}"
            ):
                sub = " · ".join(
                    x
                    for x in (occasion_when(occ), "" if occ.active else "Inactive", occ.notes)
                    if x
                )
                st.markdown(
                    f'<div class="gm-hist-name">{html.escape(occ.name)}</div>'
                    f'<div class="gm-hist-sub">{html.escape(sub)}</div>',
                    unsafe_allow_html=True,
                    width="stretch",
                )
                if st.button(
                    ":material/edit:",
                    key=f"oeditbtn-{oid}",
                    help=f"Edit {occ.name}",
                    type="tertiary",
                    width="content",
                ):
                    st.session_state["editing_occasion"] = None if editing == oid else oid
                    st.rerun()
            if editing == oid:
                _edit_panel(occ, store=store)
