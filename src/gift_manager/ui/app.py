"""Gift Manager — season board (run: just ui)."""

from __future__ import annotations

import html
import sys
from dataclasses import replace
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

# Streamlit runs this file as a script; make `gift_manager` importable without an install
# (Streamlit Cloud only pip-installs requirements.txt).
_SRC = Path(__file__).resolve().parents[2]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from gift_manager.config import get_settings
from gift_manager.domain.board import (
    Upcoming,
    all_finished,
    archive_idea,
    archived_by_occasion,
    board_ideas,
    card_only_for_occasion,
    done_label,
    gets_card,
    idea_recipients,
    ideas_by_person,
    is_card_sent,
    is_closed,
    is_done,
    next_occasion_index,
    recipients_for_occasion,
    run_season_closes,
    set_card_sent,
    set_closed,
    set_done,
    set_purchased,
    shows_ask_from,
    sort_archived,
    unarchive_gift,
    upcoming_occasions,
)
from gift_manager.domain.season import occasion_end_date
from gift_manager.feedback import feedback_enabled, submit_feedback
from gift_manager.models import ArchivedGift, Idea, Occasion, Person
from gift_manager.pricing import resolve_price
from gift_manager.store.base import GiftStore
from gift_manager.store.factory import get_store
from gift_manager.ui.asklist import ask_list_page
from gift_manager.ui.auth import require_login
from gift_manager.ui.history import gift_history_editor
from gift_manager.ui.occasions import occasions_page as render_occasions
from gift_manager.ui.people import people_page as render_people
from gift_manager.ui.view import (
    CSS,
    Tag,
    archived_row_html,
    archived_toggle_label,
    board_stats,
    card_header_html,
    card_meta,
    card_row_html,
    countdown_text,
    existing_ideas_line,
    header_countdown,
    idea_peek,
    idea_subline,
    person_subline,
    plural,
    stats_html,
    status_tag,
    tile_label,
    toggle_label,
    upcoming_row_html,
)

NOTION_HUB_URL = "https://app.notion.com/p/425eab9e05398143a195c4548b6b5aaa"


@st.cache_resource
def _store() -> GiftStore:
    return get_store()


def _today(tz: str) -> date:
    return datetime.now(ZoneInfo(tz)).date()


def default_year(occasion: Occasion, people: list[Person], today: date) -> int:
    """This year if the occasion is still ahead for anyone on its list, else next year."""
    for person in recipients_for_occasion(people, occasion) or [Person("", "")]:
        end = occasion_end_date(occasion=occasion, person=person, year=today.year)
        if end is None or end >= today:
            return today.year
    return today.year + 1


def _names(ids: tuple[str, ...], people_by_id: dict[str, Person]) -> str:
    return ", ".join(people_by_id[i].name for i in ids if i in people_by_id)


def _sidebar(
    occasions: list[Occasion], people: list[Person], today: date, store: GiftStore, settings
) -> tuple:
    with st.sidebar:
        if settings.demo_mode:
            st.info("Demo mode: sample data, nothing is saved to Notion.")
        by_id = {o.occasion_id: o for o in occasions}
        # The strip on the board covers the next 60 days. "Plan ahead" opens any occasion,
        # e.g. a birthday in July. Tapping a strip tile clears it (new widget key).
        picked = st.pills(
            "Plan ahead",
            list(by_id),
            default=None,
            format_func=lambda oid: by_id[oid].name,
            key=f"occasion-{st.session_state.get('picker_gen', 0)}",
            help="Open any occasion, even one more than 60 days away.",
        )
        occasion = by_id.get(picked or "")
        year = None
        if occasion is not None:
            # Default to the next time this occasion comes around (Valentine's in Nov → next).
            year = int(
                st.number_input(
                    "Year",
                    2000,
                    2100,
                    value=default_year(occasion, people, today),
                    step=1,
                    key=f"year-{occasion.occasion_id}",
                )
            )
        if st.button("Close past seasons", use_container_width=True):
            n = run_season_closes(store, today=today)
            st.toast(f"Archived {n} gift(s)." if n else "Nothing to close.")
        st.link_button("Open Notion hub ↗", NOTION_HUB_URL, use_container_width=True)
        if feedback_enabled(settings):
            with st.expander("Send feedback"), st.form("feedback", clear_on_submit=True):
                title = st.text_input("Summary")
                body = st.text_area("Details")
                if st.form_submit_button("Send") and title.strip():
                    try:
                        url = submit_feedback(settings, title=title, body=body)
                        st.success(f"Thanks! [View issue]({url})")
                    except Exception as exc:  # noqa: BLE001
                        st.error(f"Couldn't send feedback: {exc}")
        else:
            st.link_button(
                "Send feedback ↗",
                f"https://github.com/{settings.github_feedback_repository}/issues/new?labels=feedback",
                use_container_width=True,
            )
        st.caption(f"Today: {today:%a %b %-d, %Y} · {settings.timezone}")
        if settings.require_auth and st.user.is_logged_in:
            st.caption(f"Signed in as {st.user.get('email', '')}")
            st.button("Sign out", on_click=st.logout, use_container_width=True)
    return occasion, year


def _occasion_picker(label: str, occasions: list[Occasion], current: str | None, key: str):
    """Selectbox over "Any" + occasions; returns an occasion_id or None."""
    ids = [None, *[o.occasion_id for o in occasions]]
    names = {o.occasion_id: o.name for o in occasions}
    index = ids.index(current) if current in ids else 0
    return st.selectbox(
        label,
        ids,
        index=index,
        format_func=lambda oid: names.get(oid, "?") if oid else "Any (every board)",
        key=key,
    )


def _person_picker(label: str, people: list[Person], current: tuple[str, ...], key: str):
    """Tap-to-toggle chips: no dropdown to dismiss on phones (a multiselect stays open)."""
    by_id = {p.person_id: p for p in people}
    return st.pills(
        label,
        list(by_id),
        selection_mode="multi",
        default=[pid for pid in current if pid in by_id],
        format_func=lambda pid: by_id[pid].name,
        key=key,
        help="Who you could suggest it to",
    )


def _detail_fields(
    key: str,
    *,
    idea: Idea | None,
    occasions: list[Occasion],
    askable: list[Person],
    show_ask: bool = True,
) -> tuple[str, list[str], str | None, str, str]:
    """Link / Ask from / Occasion / Notes / Price, two per row (stacks on phones)."""
    row1 = st.columns(2)
    with row1[0]:
        link = st.text_input(
            "Link",
            value=idea.link if idea else "",
            key=f"{key}-link",
            placeholder="Where to buy it (https://…)",
        )
    ask: list[str] = list(idea.ask_from_person_ids) if idea else []
    if show_ask:
        with row1[1]:
            ask = _person_picker(
                "Ask from", askable, idea.ask_from_person_ids if idea else (), f"{key}-askfrom"
            )
    row2 = st.columns(2)
    with row2[0]:
        occ = _occasion_picker(
            "Occasion", occasions, idea.occasion_id if idea else None, f"{key}-occ"
        )
    with row2[1]:
        notes = st.text_input(
            "Notes",
            value=idea.notes if idea else "",
            key=f"{key}-notes",
            placeholder="Anything else (optional)",
        )
    with st.columns(2)[0]:
        price = st.text_input(
            "Price",
            value=f"{idea.price:,.0f}" if idea and idea.price is not None else "",
            key=f"{key}-price",
            placeholder="Filled in from the link, or type one",
        )
    return link.strip(), ask, occ, notes.strip(), price


def _price_for(link: str, idea: Idea | None, typed: str = "") -> float | None:
    with st.spinner("Looking up the price…"):
        return resolve_price(
            link,
            old_link=idea.link if idea else "",
            old_price=idea.price if idea else None,
            typed=typed,
        )


def _edit_panel(idea: Idea, *, store: GiftStore, ctx: dict) -> None:
    key = f"edit-{idea.idea_id}"
    with st.container(border=True, key=f"panel-{idea.idea_id}"), st.form(key, border=False):
        title = st.text_input("Gift idea", value=idea.title, key=f"{key}-title")
        recipients = {p.person_id: p for p in ctx["people"]}
        recipient_ids = list(recipients)
        recipient = st.selectbox(
            "For",
            recipient_ids,
            index=recipient_ids.index(idea.recipient_id) if idea.recipient_id in recipients else 0,
            format_func=lambda pid: recipients[pid].name,
            key=f"{key}-for",
            help="Move this idea to someone else's card.",
        )
        link, ask, occ, notes, price_in = _detail_fields(
            key,
            idea=idea,
            occasions=ctx["occasions"],
            askable=ctx["askable"],
            show_ask=ctx["show_ask"].get(idea.recipient_id, False),
        )
        with st.container(horizontal=True, horizontal_alignment="right"):
            archive = st.form_submit_button("Archive", width="content")
            cancel = st.form_submit_button("Cancel", width="content")
            save = st.form_submit_button("Save", type="primary", width="content")
    if cancel:
        st.session_state.pop("editing", None)
        st.rerun()
    if archive:
        archive_idea(store, idea, people=ctx["people"], occasions=ctx["occasions"])
        st.session_state.pop("editing", None)
        st.toast(f"Archived “{idea.title}”.")
        st.rerun()
    if save:
        if not title.strip():
            st.error("Gift idea can't be empty.")
            return
        year = idea.year if occ == idea.occasion_id else None
        store.upsert_idea(
            replace(
                idea,
                title=title.strip(),
                recipient_id=recipient or idea.recipient_id,
                link=link,
                price=_price_for(link, idea, price_in),
                ask_from_person_ids=tuple(ask),
                occasion_id=occ,
                year=year,
                notes=notes,
            )
        )
        st.session_state.pop("editing", None)
        st.rerun()


def _idea_row(idea: Idea, *, store: GiftStore, ctx: dict) -> None:
    """One idea. With no occasion in ctx (Ideas page) there's no Purchased box: buying stamps
    the open board's occasion and year."""
    occasion: Occasion | None = ctx["occasion"]
    # Horizontal container (not st.columns) so the row stays one line on phones.
    with st.container(
        horizontal=True,
        wrap=False,
        vertical_alignment="top",
        gap="small",
        key=f"idearow-{idea.idea_id}",
    ):
        bought = idea.purchased
        if occasion is not None:
            bought = st.checkbox(
                "Purchased",
                value=idea.purchased,
                key=f"buy-{idea.idea_id}",
                label_visibility="collapsed",
                width="content",
            )
        title = f":gray[~~{idea.title}~~]" if idea.purchased else f"**{idea.title}**"
        sub = idea_subline(idea, ctx["people_by_id"])
        occ_name = ctx["occ_names"].get(idea.occasion_id or "")
        if occ_name:
            if idea.purchased and occasion is None:
                sub = " · ".join(x for x in (f"{occ_name} {idea.year or ''}".strip(), sub) if x)
            elif not idea.purchased:
                sub = " · ".join(x for x in (sub, f"{occ_name} only") if x)
        st.markdown(title + (f"  \n:gray[{sub}]" if sub else ""), width="stretch")
        editing = st.session_state.get("editing") == idea.idea_id
        if st.button(
            ":material/edit:",
            key=f"editbtn-{idea.idea_id}",
            help="Edit this idea",
            type="tertiary",
            width="content",
        ):
            st.session_state["editing"] = None if editing else idea.idea_id
            st.rerun()
    if occasion is not None and bought != idea.purchased:
        store.upsert_idea(
            set_purchased(
                idea, purchased=bought, occasion_id=occasion.occasion_id, year=ctx["year"]
            )
        )
        st.rerun()
    if editing:
        _edit_panel(idea, store=store, ctx=ctx)


def _add_idea_form(store: GiftStore, recipient: Person, ctx: dict) -> None:
    askable = [p for p in ctx["askable"] if p.person_id != recipient.person_id]
    with st.form(f"add-{recipient.person_id}", clear_on_submit=True, border=False):
        with st.container(horizontal=True, wrap=False, vertical_alignment="bottom"):
            title = st.text_input(
                "New idea",
                placeholder="Add a gift idea…",
                label_visibility="collapsed",
                width="stretch",
            )
            submitted = st.form_submit_button("Add", type="primary", width="content")
        with st.expander("＋ More details"):
            fields = _detail_fields(
                f"add-{recipient.person_id}",
                idea=None,
                occasions=ctx["occasions"],
                askable=askable,
                show_ask=shows_ask_from(recipient, ctx["people"]),
            )
        if submitted and title.strip():
            _save_new_idea(store, recipient, title, fields)
            st.rerun()


def _save_new_idea(store: GiftStore, recipient: Person, title: str, fields: tuple) -> None:
    link, ask, occ, notes, price_in = fields
    store.upsert_idea(
        Idea(
            idea_id="",
            title=title.strip(),
            recipient_id=recipient.person_id,
            link=link,
            price=_price_for(link, None, price_in),
            ask_from_person_ids=tuple(ask),
            occasion_id=occ,
            notes=notes,
        )
    )


@st.dialog("Add a gift idea")
def _quick_add_dialog(store: GiftStore) -> None:
    """Add an idea for anyone in People, whether or not they're on the open board."""
    try:
        people = idea_recipients(store.list_people(active_only=False))
        occasions = store.list_occasions()
        ideas = store.list_ideas()
    except Exception as exc:  # noqa: BLE001
        st.error(f"Couldn't load from Notion: {exc}")
        return
    by_id = {p.person_id: p for p in people}
    # Outside the form, so picking someone shows what's already on their list.
    pid = st.selectbox(
        "For",
        list(by_id),
        index=None,
        format_func=lambda i: by_id[i].name,
        placeholder="Who is it for?",
        key="quick-for",
    )
    recipient = by_id.get(pid or "")
    if recipient:
        st.caption(existing_ideas_line([i for i in ideas if i.recipient_id == pid]))
        if not (recipient.active and recipient.occasion_ids):
            st.caption(
                f"{recipient.name} isn't on a gift board, so their ideas show on the Ideas page. "
                "Add a gift occasion on the People page to see them on a board too."
            )
    with st.form("quick-add-form", border=False):
        title = st.text_input("Gift idea", key="quick-title", placeholder="What's the idea?")
        with st.expander("＋ More details"):
            fields = _detail_fields(
                "quick",
                idea=None,
                occasions=occasions,
                askable=[
                    p for p in people if p.active and p.askable_for_wish_list and p != recipient
                ],
                show_ask=recipient is not None and shows_ask_from(recipient, people),
            )
        submitted = st.form_submit_button("Add idea", type="primary", width="stretch")
    if not submitted:
        return
    if recipient is None:
        st.error("Pick who it's for.")
        return
    if not title.strip():
        st.error("Type the gift idea.")
        return
    try:
        _save_new_idea(store, recipient, title, fields)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Couldn't save to Notion: {exc}")
        return
    # A toast sent from inside a dialog vanishes with it; show it on the next page run.
    st.session_state["quick_added"] = f"Added “{title.strip()}” for {recipient.name}."
    st.rerun()


def _quick_add_button() -> None:
    """Floating button on every page."""
    if note := st.session_state.pop("quick_added", None):
        st.toast(note)
    if st.button("＋ Add idea", key="quickadd", type="primary", width="content"):
        _quick_add_dialog(_store())


def _is_open(person_id: str) -> bool:
    return person_id in st.session_state.setdefault("open_cards", set())


def _set_open(person_id: str, is_open: bool) -> None:
    cards: set[str] = st.session_state.setdefault("open_cards", set())
    if is_open:
        cards.add(person_id)
    else:
        cards.discard(person_id)


def _recipient_card(recipient: Person, ideas: list[Idea], **ctx) -> None:
    occasion: Occasion = ctx["occasion"]
    year: int = ctx["year"]
    people_by_id: dict[str, Person] = ctx["people_by_id"]
    store: GiftStore = ctx["store"]
    pid = recipient.person_id
    end = occasion_end_date(occasion=occasion, person=recipient, year=year)
    tag = status_tag(recipient, ideas, end=end, today=ctx["today"], year=year)
    with st.container(border=True, key=f"card-{pid}"):
        # Line 1: avatar, name, status tag. Line 2: counts + Done (so they never collide).
        st.markdown(card_header_html(recipient, tag), unsafe_allow_html=True)
        meta = card_meta(recipient, ideas, occasion=occasion, year=year, people_by_id=people_by_id)
        with st.container(
            horizontal=True, wrap=False, vertical_alignment="center", key=f"meta-{pid}"
        ):
            st.markdown(
                f'<div class="gm-meta">{html.escape(meta)}</div>',
                unsafe_allow_html=True,
                width="stretch",
            )
            if st.checkbox(
                "Done",
                value=False,
                key=f"done-{pid}-{occasion.occasion_id}-{year}",
                width="content",
            ):
                set_done(store, recipient, occasion, year, True)
                st.session_state["ticked"] = True
                st.rerun()
        st.progress(sum(i.purchased for i in ideas) / len(ideas) if ideas else 0.0)

        is_open = _is_open(pid)
        if not is_open:
            st.markdown(
                f'<div class="gm-peek">{html.escape(idea_peek(ideas))}</div>',
                unsafe_allow_html=True,
            )
        n_bought = sum(i.purchased for i in ideas)
        label = toggle_label(len(ideas) - n_bought, n_bought, is_open)
        if st.button(label, key=f"toggle-{pid}", width="stretch"):
            _set_open(pid, not is_open)
            st.rerun()
        if not is_open:
            return
        # Show every row in full. A fixed-height scroll box here cut rows off at its top
        # and bottom edges on phones; the toggle above collapses long lists instead.
        if not ideas:
            st.markdown(":gray[_No ideas yet._]")
        for idea in ideas:
            _idea_row(idea, store=store, ctx=ctx)
        _add_idea_form(store, recipient, ctx)


def _cards_section(card_people: list[Person], ctx: dict) -> None:
    """Everyone getting a card this occasion: card-only people and gift people with a card."""
    occasion: Occasion = ctx["occasion"]
    year: int = ctx["year"]
    sent_n = sum(is_card_sent(p, occasion, year) for p in card_people)
    st.markdown(
        f'<div class="gm-cards-h">✉️ Cards<span>{sent_n} of {len(card_people)} sent · '
        "tick when the card is in the mail</span></div>",
        unsafe_allow_html=True,
    )
    with st.container(border=True, key="cardlist"):
        for person in card_people:
            sent = is_card_sent(person, occasion, year)
            when = ""
            if occasion.date_source == "person_birthday":
                end = occasion_end_date(occasion=occasion, person=person, year=year)
                when = f"{end:%b %-d}" if end else "no birthday set"
            everyone = ctx["all_people_by_id"]
            members = ", ".join(everyone[m].name for m in person.member_ids if m in everyone)
            with st.container(
                horizontal=True,
                wrap=False,
                vertical_alignment="center",
                key=f"cardrow-{person.person_id}",
            ):
                ticked = st.checkbox(
                    "Sent",
                    value=sent,
                    key=f"sent-{person.person_id}-{occasion.occasion_id}-{year}",
                    label_visibility="collapsed",
                    width="content",
                )
                st.markdown(
                    card_row_html(person, sent=sent, when=when, members=members),
                    unsafe_allow_html=True,
                    width="stretch",
                )
            if ticked != sent:
                set_card_sent(ctx["store"], person, occasion, year, ticked)
                st.session_state["ticked"] = True
                st.rerun()


def _done_section(done: list[Person], grouped: dict[str, list[Idea]], ctx: dict) -> None:
    occasion: Occasion = ctx["occasion"]
    year: int = ctx["year"]
    st.markdown(
        f'<div class="gm-done-h">Done for {html.escape(done_label(occasion, year))} · '
        f"{len(done)}</div>",
        unsafe_allow_html=True,
    )
    for person in done:
        ideas = grouped.get(person.person_id, [])
        bought = sum(i.purchased for i in ideas)
        open_n = len(ideas) - bought
        pid = person.person_id
        with st.container(border=True, key=f"donerow-{pid}"):
            with st.container(
                horizontal=True, wrap=False, vertical_alignment="center", key=f"donehead-{pid}"
            ):
                st.markdown(
                    f'<span class="gm-tick">✓</span> <b>{html.escape(person.name)}</b> · '
                    f"{bought} bought · {plural(open_n, 'open idea')} kept for next time",
                    unsafe_allow_html=True,
                    width="stretch",
                )
                if st.button("Undo", key=f"undo-{pid}", type="tertiary", width="content"):
                    set_done(ctx["store"], person, occasion, year, False)
                    st.rerun()
            if not ideas:
                continue
            # Same show/hide toggle as the gift cards, so done people's gifts stay reachable.
            is_open = _is_open(pid)
            if st.button(
                toggle_label(open_n, bought, is_open), key=f"toggle-{pid}", width="stretch"
            ):
                _set_open(pid, not is_open)
                st.rerun()
            if is_open:
                for idea in ideas:
                    _idea_row(idea, store=ctx["store"], ctx=ctx)


def _archived_row(
    gift: ArchivedGift,
    *,
    store: GiftStore,
    people: list[Person],
    occasions: list[Occasion],
    today: date,
    grouped: bool = False,
) -> None:
    """One Archived gifts row with edit and Unarchive (Ideas page)."""
    people_by_id = {p.person_id: p for p in people}
    occ_by_id = {o.occasion_id: o for o in occasions}
    with st.container(
        horizontal=True,
        wrap=False,
        vertical_alignment="center",
        key=f"histrow-{gift.gift_id}",
    ):
        st.markdown(
            archived_row_html(gift, people_by_id, occ_by_id, grouped=grouped),
            unsafe_allow_html=True,
            width="stretch",
        )
        editing = st.session_state.get("editing_gift") == gift.gift_id
        if st.button(
            ":material/edit:",
            key=f"histedit-{gift.gift_id}",
            help="Edit or delete this gift",
            type="tertiary",
            width="content",
        ):
            st.session_state["editing_gift"] = None if editing else gift.gift_id
            st.rerun()
        if st.button(
            "Unarchive", key=f"unarchive-{gift.gift_id}", type="tertiary", width="content"
        ):
            idea = unarchive_gift(store, gift, people=people, occasions=occasions, today=today)
            note = "" if idea.purchased == gift.purchased else " as an open idea"
            st.toast(f"Moved “{idea.title}” back to ideas{note}.")
            st.rerun()
    if st.session_state.get("editing_gift") == gift.gift_id:
        gift_history_editor(store, gift, people=people, occasions=occasions)


def _pick_tile(key: str) -> None:
    st.session_state["tile"] = key
    # A fresh "Plan ahead" picker, so the strip wins over an earlier sidebar pick.
    st.session_state["picker_gen"] = st.session_state.get("picker_gen", 0) + 1


def _strip(tiles: list[Upcoming], picked: Upcoming | None, today: date) -> None:
    """Date tiles for the next 60 days, soonest first; swipe sideways on a phone."""
    if not tiles:
        st.caption("Nothing coming up in the next 60 days. Use Plan ahead in the menu.")
        return
    with st.container(horizontal=True, wrap=False, gap="small", key="strip"):
        for i, tile in enumerate(tiles):
            on = picked is not None and tile.key == picked.key
            st.button(
                tile_label(tile, today),
                key=f"tile-{i}-{'on' if on else 'off'}{'-fin' if tile.finished else ''}",
                type="primary" if on else "secondary",
                on_click=_pick_tile,
                args=(tile.key,),
                width="content",
            )


def board_page() -> None:
    settings = get_settings()
    if not settings.demo_mode and not settings.notion_configured:
        st.title("🎁 Gift Manager")
        st.warning(
            "Notion isn't connected yet. Run `just wizard` in a terminal (or add NOTION_API_KEY "
            "to `.env` / Streamlit secrets). To try the app with sample data: `just demo`."
        )
        st.stop()

    store = _store()
    today = _today(settings.timezone)
    try:
        if "closed_on" not in st.session_state:
            run_season_closes(store, today=today)
            st.session_state["closed_on"] = today
        occasions = store.list_occasions()
        people = store.list_people()
        ideas = store.list_ideas()
    except Exception as exc:  # noqa: BLE001
        st.error(f"Couldn't load from Notion: {exc}")
        st.caption("Check the integration is connected to the Gift Manager hub page.")
        st.stop()

    if not occasions:
        st.warning("No active occasions. Add one on the Occasions page.")
        st.stop()
    tiles = upcoming_occasions(occasions, people, today, ideas=ideas)
    by_key = {t.key: t for t in tiles}
    if st.session_state.pop("move_on", False):
        st.session_state.pop("tile", None)
    picked = by_key.get(st.session_state.get("tile", ""))
    if st.session_state.pop("ticked", False) and picked and picked.finished:
        # The last Done tick just finished the open occasion: move on to the next one.
        st.session_state.pop("tile", None)
        st.toast(f"🎉 {picked.title} is done. On to the next one!")
        picked = None
    if picked is None:
        picked = next((t for t in tiles if not t.finished), None)

    plan, plan_year = _sidebar(occasions, people, today, store, settings)
    person: Person | None = None
    if plan is not None and plan_year is not None:
        occasion, year, picked = plan, plan_year, None
    elif picked is not None:
        occasion, year, person = picked.occasion, picked.year, picked.person
    else:
        occasion = occasions[next_occasion_index(occasions, people, today)]
        year = default_year(occasion, people, today)

    _strip(tiles, picked, today)

    recipients = recipients_for_occasion(people, occasion)
    card_people = card_only_for_occasion(people, occasion)
    if person is not None:
        # A birthday tile is one person's birthday.
        recipients = [r for r in recipients if r.person_id == person.person_id]
        card_people = [p for p in card_people if p.person_id == person.person_id]
    grouped = board_ideas(ideas, occasion_id=occasion.occasion_id, year=year)
    head = st.columns([0.6, 0.4], vertical_alignment="center")
    title = picked.title if picked and person else f"{occasion.name} {year}"
    head[0].title(title)
    if picked is not None:
        countdown = countdown_text((picked.when - today).days, picked.when)
    else:
        countdown = header_countdown(occasion, recipients, year=year, today=today)
    if countdown:
        head[1].markdown(
            f'<div style="text-align:right"><span class="gm-count">{html.escape(countdown)}'
            "</span></div>",
            unsafe_allow_html=True,
        )
    done = [r for r in recipients if is_done(r, occasion, year)]
    active = [r for r in recipients if r not in done]
    stats = board_stats(recipients, grouped, done_ids={p.person_id for p in done})
    card_tracked = [r for r in recipients if gets_card(r, occasion)] + card_people
    stats = replace(
        stats,
        cards_sent=sum(is_card_sent(p, occasion, year) for p in card_tracked),
        cards_total=len(card_tracked),
    )
    st.markdown(stats_html(stats), unsafe_allow_html=True)

    if not recipients and not card_people:
        st.info(
            f"Nobody is set up for {occasion.name}. On the People page, add "
            f"{occasion.name} to someone's Gift occasions."
        )
    ctx = {
        "store": store,
        "occasion": occasion,
        "year": year,
        "today": today,
        "people": people,
        "occasions": occasions,
        "people_by_id": {p.person_id: p for p in people},
        "askable": [p for p in people if p.askable_for_wish_list],
        "show_ask": {p.person_id: shows_ask_from(p, people) for p in people},
        "occ_names": {o.occasion_id: o.name for o in occasions},
        "all_people_by_id": {p.person_id: p for p in store.list_people(active_only=False)},
    }
    # Finished = everyone ticked Done, or (holidays) marked done by hand. Past dates move
    # on by themselves. Birthdays have no holiday-level close: each birthday is its own event.
    birthday = occasion.date_source == "person_birthday"
    closed = not birthday and is_closed(occasion, year)
    finished = closed or all_finished(recipients, card_people, occasion, year)
    with st.container(horizontal=True, key="cardtools"):
        # Expand/Collapse only apply to open gift cards; hide them when there are none.
        if active and st.button("Expand all", width="content"):
            st.session_state["open_cards"] = {r.person_id for r in active}
            st.rerun()
        if active and st.button("Collapse all", width="content"):
            st.session_state["open_cards"] = set()
            st.session_state.pop("editing", None)
            st.rerun()
        if (
            not birthday
            and not finished
            and st.button(f"✓ Mark {occasion.name} done", width="content", key="close-occasion")
        ):
            set_closed(store, occasion, year, True)
            st.session_state["move_on"] = True
            st.toast(f"🎉 {title} is done. On to the next one!")
            st.rerun()
    if finished:
        with st.container(horizontal=True, vertical_alignment="center", key="alldone"):
            why = "is marked done" if closed else "is done: every gift ticked and every card sent"
            if person is not None:
                why = "is done"
            st.success(
                f"🎉 {title} {why}, so the board opens on the next occasion.",
                width="stretch",
            )
            if closed and st.button("Reopen", key="reopen-occasion", width="content"):
                set_closed(store, occasion, year, False)
                st.rerun()
    # Gifts, then Cards. Once every gift is done the Gifts section folds up (tap to open),
    # and if a card is still to send, Cards jumps to the top.
    gifts_done = bool(recipients) and not active
    cards_first = gifts_done and not all(is_card_sent(p, occasion, year) for p in card_tracked)
    if card_tracked and cards_first:
        _cards_section(card_tracked, ctx)
    if recipients:
        st.markdown(
            f'<div class="gm-cards-h">🎁 Gifts<span>{len(done)} of {len(recipients)} done'
            "</span></div>",
            unsafe_allow_html=True,
        )
    if gifts_done:
        gifts_open = st.session_state.get("gifts_open", False)
        label = "Hide gifts ▴" if gifts_open else f"Everyone's done · show gifts ({len(done)}) ▾"
        if st.button(label, key="toggle-gifts", width="stretch"):
            st.session_state["gifts_open"] = not gifts_open
            st.rerun()
        if gifts_open:
            _done_section(done, grouped, ctx)
    else:
        # One st.columns row per pair, so phones (where columns stack) keep the same order.
        for start in range(0, len(active), 2):
            cols = st.columns(2, gap="medium")
            for col, recipient in zip(cols, active[start : start + 2], strict=False):
                with col:
                    _recipient_card(recipient, grouped.get(recipient.person_id, []), **ctx)
        if done:
            _done_section(done, grouped, ctx)
    if card_tracked and not cards_first:
        _cards_section(card_tracked, ctx)
    later = [t for t in tiles if not t.finished and t != picked]
    if later:
        st.markdown('<div class="gm-done-h">Also coming up</div>', unsafe_allow_html=True)
        for tile in later:
            st.markdown(upcoming_row_html(tile, today), unsafe_allow_html=True)


def _archived_section(person: Person, archived: list[ArchivedGift], ctx: dict) -> None:
    """Past gifts and archived ideas for one person, by occasion, most recent first."""
    pid = person.person_id
    open_key = f"archived:{pid}"
    is_open = _is_open(open_key)
    label = archived_toggle_label(len(archived), is_open)
    if st.button(label, key=f"archtoggle-{pid}", type="tertiary", width="content"):
        _set_open(open_key, not is_open)
        st.rerun()
    if not is_open:
        return
    with st.container(key=f"archived-{pid}"):
        for group in archived_by_occasion(archived, person, ctx["all_occasions"]):
            st.markdown(
                f'<div class="gm-arch-h">{html.escape(group.label)}</div>', unsafe_allow_html=True
            )
            for gift in group.gifts:
                _archived_row(
                    gift,
                    store=ctx["store"],
                    people=ctx["people"],
                    occasions=ctx["all_occasions"],
                    today=ctx["today"],
                    grouped=True,
                )


def _ideas_card(person: Person, ideas: list[Idea], archived: list[ArchivedGift], ctx: dict) -> None:
    pid = person.person_id
    n_bought = sum(i.purchased for i in ideas)
    n_open = len(ideas) - n_bought
    tag = Tag(plural(n_open, "idea"), "blue") if n_open else Tag("No ideas", "gray")
    with st.container(border=True, key=f"card-{pid}"):
        st.markdown(card_header_html(person, tag), unsafe_allow_html=True)
        sub = person_subline(person, ctx["occ_by_id"], ctx["people_by_id"])
        st.markdown(f'<div class="gm-meta">{html.escape(sub)}</div>', unsafe_allow_html=True)
        # Own key, so opening someone here doesn't open them on the board.
        open_key = f"ideas:{pid}"
        is_open = _is_open(open_key)
        if not is_open and ideas:
            st.markdown(
                f'<div class="gm-peek">{html.escape(idea_peek(ideas))}</div>',
                unsafe_allow_html=True,
            )
        if st.button(toggle_label(n_open, n_bought, is_open), key=f"toggle-{pid}", width="stretch"):
            _set_open(open_key, not is_open)
            st.rerun()
        if is_open:
            for idea in ideas:
                _idea_row(idea, store=ctx["store"], ctx=ctx)
            _add_idea_form(ctx["store"], person, ctx)
        if archived:
            _archived_section(person, archived, ctx)


def ideas_page() -> None:
    """Everyone's ideas in one place, whatever the season."""
    settings = get_settings()
    st.title("💡 Ideas")
    if not settings.demo_mode and not settings.notion_configured:
        st.warning("Notion isn't connected yet. See the Setup page.")
        st.stop()
    store = _store()
    try:
        everyone = idea_recipients(store.list_people(active_only=False))
        all_occasions = store.list_occasions(active_only=False)
        ideas = store.list_ideas()
        archived: dict[str, list[ArchivedGift]] = {}
        for gift in store.list_archived_gifts():
            archived.setdefault(gift.recipient_id, []).append(gift)
    except Exception as exc:  # noqa: BLE001
        st.error(f"Couldn't load from Notion: {exc}")
        st.stop()
    grouped = ideas_by_person(ideas)
    # Keep an inactive occasion pickable if an idea has it, so editing doesn't drop it.
    used = {i.occasion_id for i in ideas}
    occasions = [o for o in all_occasions if o.active or o.occasion_id in used]
    # Inactive people only take up space here if they have ideas, open or archived.
    shown = [p for p in everyone if p.active or p.person_id in grouped or p.person_id in archived]
    names = {p.person_id: p.name for p in shown}
    st.caption("Everyone's gift ideas, any time of year. To mark one bought, use the Season board.")
    pick = st.selectbox(
        "Person",
        [None, *names],
        format_func=lambda pid: names[pid] if pid else "Everyone",
        key="ideas-person",
    )
    if pick:
        shown = [p for p in shown if p.person_id == pick]
    with st.container(horizontal=True, key="ideastools"):
        if st.button("Expand all", width="content"):
            for p in shown:
                _set_open(f"ideas:{p.person_id}", True)
            st.rerun()
        if st.button("Collapse all", width="content"):
            for p in shown:
                _set_open(f"ideas:{p.person_id}", False)
                _set_open(f"archived:{p.person_id}", False)
            st.session_state.pop("editing", None)
            st.session_state.pop("editing_gift", None)
            st.rerun()
    ctx = {
        "store": store,
        "occasion": None,
        "today": _today(settings.timezone),
        "all_occasions": all_occasions,
        "people": everyone,
        "occasions": occasions,
        "people_by_id": {p.person_id: p for p in everyone},
        "askable": [p for p in everyone if p.active and p.askable_for_wish_list],
        "show_ask": {p.person_id: shows_ask_from(p, everyone) for p in everyone},
        "occ_names": {o.occasion_id: o.name for o in all_occasions},
        "occ_by_id": {o.occasion_id: o for o in all_occasions},
    }
    for start in range(0, len(shown), 2):
        cols = st.columns(2, gap="medium")
        for col, person in zip(cols, shown[start : start + 2], strict=False):
            with col:
                pid = person.person_id
                _ideas_card(person, grouped.get(pid, []), archived.get(pid, []), ctx)
    if pick:
        return
    # Rows whose person was cleared or deleted would otherwise be unreachable in the app.
    known = {p.person_id for p in everyone}
    orphans = [g for pid, rows in archived.items() if pid not in known for g in rows]
    if orphans:
        st.markdown('<div class="gm-done-h">Archived, no person</div>', unsafe_allow_html=True)
        with st.container(border=True, key="histlist"):
            for gift in sort_archived(orphans):
                _archived_row(
                    gift,
                    store=store,
                    people=everyone,
                    occasions=all_occasions,
                    today=ctx["today"],
                )
    gift_history_editor(store, None, people=everyone, occasions=all_occasions)


def ask_list_route() -> None:
    settings = get_settings()
    if not settings.demo_mode and not settings.notion_configured:
        st.title("📤 Ask list")
        st.warning("Notion isn't connected yet. See the Setup page.")
        st.stop()
    store = _store()
    occasions = store.list_occasions()
    if not occasions:
        st.warning("No active occasions. Add one on the Occasions page.")
        st.stop()
    people = store.list_people()
    soonest = next_occasion_index(occasions, people, _today(settings.timezone))
    ask_list_page(store, occasions, people, soonest)


def people_page() -> None:
    settings = get_settings()
    if not settings.demo_mode and not settings.notion_configured:
        st.title("👥 People")
        st.warning("Notion isn't connected yet. See the Setup page.")
        st.stop()
    render_people(_store())


def occasions_page() -> None:
    settings = get_settings()
    if not settings.demo_mode and not settings.notion_configured:
        st.title("📅 Occasions")
        st.warning("Notion isn't connected yet. See the Setup page.")
        st.stop()
    render_occasions(_store())


def main() -> None:
    st.set_page_config(
        page_title="Gift Manager",
        page_icon="🎁",
        layout="wide",
        initial_sidebar_state="auto",  # open on desktop, collapsed on phones; always toggleable
    )
    st.markdown(CSS, unsafe_allow_html=True)
    require_login(get_settings())
    pages = [
        st.Page(board_page, title="Season board", icon=":material/redeem:", default=True),
        st.Page(ideas_page, title="Ideas", icon=":material/lightbulb:", url_path="ideas"),
        st.Page(people_page, title="People", icon=":material/group:", url_path="people"),
        st.Page(occasions_page, title="Occasions", icon=":material/event:", url_path="occasions"),
        st.Page(ask_list_route, title="Ask list", icon=":material/send:", url_path="ask-list"),
        st.Page(Path(__file__).with_name("setup_page.py"), title="Setup", icon=":material/tune:"),
    ]
    nav = st.navigation(pages, position="hidden")
    # Brand above the page links, as in the approved mockup. The sidebar collapses via its
    # built-in toggle (and starts collapsed on phones).
    with st.sidebar:
        st.markdown(
            '<div class="gm-brand">🎁 Gift Manager</div>'
            '<div class="gm-brand-sub">Household gift lists</div>',
            unsafe_allow_html=True,
        )
        for page in pages:
            st.page_link(page)
        st.divider()
    settings = get_settings()
    # Before the page, which may st.stop() early.
    if settings.demo_mode or settings.notion_configured:
        _quick_add_button()
    nav.run()


if __name__ == "__main__":
    main()
