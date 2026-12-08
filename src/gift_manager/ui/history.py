"""Gift history editor: fix, add, or delete Archived gifts rows without opening Notion."""

from __future__ import annotations

from dataclasses import replace
from datetime import date

import streamlit as st

from gift_manager.models import ArchivedGift, Occasion, Person
from gift_manager.store.base import GiftStore


def _gift_fields(
    key: str, gift: ArchivedGift | None, *, people: list[Person], occasions: list[Occasion]
) -> ArchivedGift:
    g = gift or ArchivedGift(gift_id="", name="", recipient_id="", purchased=True)
    by_pid = {p.person_id: p for p in people}
    by_oid = {o.occasion_id: o for o in occasions}
    what = st.text_input("Gift", value=g.what or g.name, key=f"{key}-what")
    row = st.columns(2)
    with row[0]:
        pids = [None, *by_pid]
        recipient = st.selectbox(
            "For",
            pids,
            index=pids.index(g.recipient_id) if g.recipient_id in by_pid else 0,
            format_func=lambda pid: by_pid[pid].name if pid else "—",
            key=f"{key}-for",
        )
    with row[1]:
        givers = st.multiselect(
            "From",
            list(by_pid),
            default=[pid for pid in g.from_person_ids if pid in by_pid],
            format_func=lambda pid: by_pid[pid].name,
            key=f"{key}-from",
            placeholder="Who gave it (gifts you received)",
        )
    row = st.columns(2)
    with row[0]:
        oids = [None, *by_oid]
        occ = st.selectbox(
            "Occasion",
            oids,
            index=oids.index(g.occasion_id) if g.occasion_id in by_oid else 0,
            format_func=lambda oid: by_oid[oid].name if oid else "—",
            key=f"{key}-occ",
        )
    with row[1]:
        year = st.number_input(
            "Year", 1900, 2100, value=g.year, step=1, key=f"{key}-year", placeholder="—"
        )
    row = st.columns(2)
    with row[0]:
        given_on = st.date_input(
            "Given on",
            value=g.given_on,
            min_value=date(1900, 1, 1),
            max_value=date(2100, 12, 31),
            format="MM/DD/YYYY",
            key=f"{key}-given",
        )
    with row[1]:
        link = st.text_input("Link", value=g.link, key=f"{key}-link")
    notes = st.text_input("Notes", value=g.notes, key=f"{key}-notes")
    purchased = st.checkbox(
        "Given (untick for an archived idea that was never bought)",
        value=g.purchased,
        key=f"{key}-bought",
    )
    return replace(
        g,
        name=what.strip(),
        what=what.strip(),
        recipient_id=recipient or "",
        from_person_ids=tuple(givers),
        occasion_id=occ,
        year=None if year is None else int(year),
        given_on=given_on if isinstance(given_on, date) else None,
        link=link.strip(),
        notes=notes.strip(),
        purchased=purchased,
    )


def gift_history_editor(
    store: GiftStore,
    gift: ArchivedGift | None,
    *,
    people: list[Person],
    occasions: list[Occasion],
) -> None:
    """Edit panel for one history row, or (``gift=None``) an "Add a past gift" form."""
    if gift is None:
        with st.expander("＋ Add a past gift"), st.form("hadd", clear_on_submit=True, border=False):
            new = _gift_fields("hadd", None, people=people, occasions=occasions)
            submitted = st.form_submit_button("Add", type="primary")
        if submitted:
            if not new.what:
                st.error("Say what the gift was.")
                return
            store.append_archived_gifts([new])
            st.toast(f"Added “{new.what}” to gift history.")
            st.rerun()
        return

    key = f"hedit-{gift.gift_id}"
    with st.container(border=True, key=f"hpanel-{gift.gift_id}"), st.form(key, border=False):
        edited = _gift_fields(key, gift, people=people, occasions=occasions)
        with st.container(horizontal=True, horizontal_alignment="right"):
            delete = st.form_submit_button("Delete", width="content")
            cancel = st.form_submit_button("Cancel", width="content")
            save = st.form_submit_button("Save", type="primary", width="content")
    if cancel:
        st.session_state.pop("editing_gift", None)
        st.rerun()
    if delete:
        store.delete_archived_gifts([gift.gift_id])
        st.session_state.pop("editing_gift", None)
        st.toast(f"Deleted “{gift.what or gift.name}” (in Notion's trash for 30 days).")
        st.rerun()
    if save:
        if not edited.what:
            st.error("Say what the gift was.")
            return
        try:
            store.update_archived_gift(edited)
        except Exception as exc:  # noqa: BLE001
            st.error(f"Couldn't save to Notion: {exc}")
            return
        st.session_state.pop("editing_gift", None)
        st.toast("Saved.")
        st.rerun()
