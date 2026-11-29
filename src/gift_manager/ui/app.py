"""Gift Manager — season board (run: just ui)."""

from __future__ import annotations

import html
import sys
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
    archive_idea,
    board_ideas,
    recipients_for_occasion,
    run_season_closes,
    set_purchased,
)
from gift_manager.domain.season import occasion_end_date
from gift_manager.feedback import feedback_enabled, submit_feedback
from gift_manager.models import Idea, Occasion, Person
from gift_manager.store.base import GiftStore
from gift_manager.store.factory import get_store
from gift_manager.ui.auth import require_login
from gift_manager.ui.view import (
    CSS,
    board_stats,
    card_header_html,
    card_meta,
    header_countdown,
    idea_subline,
    stats_html,
    status_tag,
)

NOTION_HUB_URL = "https://app.notion.com/p/425eab9e05398143a195c4548b6b5aaa"


@st.cache_resource
def _store() -> GiftStore:
    return get_store()


def _today(tz: str) -> date:
    return datetime.now(ZoneInfo(tz)).date()


def next_occasion_index(occasions: list[Occasion], people: list[Person], today: date) -> int:
    """Index of the occasion coming up soonest for anyone on its list (wraps into next year)."""

    def soonest(occ: Occasion) -> int:
        best = 10_000
        for person in recipients_for_occasion(people, occ) or [Person("", "")]:
            for year in (today.year, today.year + 1):
                end = occasion_end_date(occasion=occ, person=person, year=year)
                if end and end >= today:
                    best = min(best, (end - today).days)
                    break
        return best

    if not occasions:
        return 0
    return min(range(len(occasions)), key=lambda i: soonest(occasions[i]))


def _names(ids: tuple[str, ...], people_by_id: dict[str, Person]) -> str:
    return ", ".join(people_by_id[i].name for i in ids if i in people_by_id)


def _sidebar(
    occasions: list[Occasion], people: list[Person], today: date, store: GiftStore, settings
) -> tuple:
    with st.sidebar:
        if settings.demo_mode:
            st.info("Demo mode: sample data, nothing is saved to Notion.")
        default = occasions[next_occasion_index(occasions, people, today)]
        by_id = {o.occasion_id: o for o in occasions}
        picked = st.pills(
            "Occasion",
            list(by_id),
            default=default.occasion_id,
            format_func=lambda oid: by_id[oid].name,
            key="occasion",
        )
        occasion = by_id.get(picked or "", default)
        year = int(st.number_input("Year", 2000, 2100, value=today.year, step=1))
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
        st.caption(f"Today: {today:%a %b %-d, %Y} · {settings.timezone}")
        if settings.require_auth and st.user.is_logged_in:
            st.caption(f"Signed in as {st.user.get('email', '')}")
            st.button("Sign out", on_click=st.logout, use_container_width=True)
    return occasion, year


def _idea_row(
    idea: Idea,
    *,
    store: GiftStore,
    occasion: Occasion,
    year: int,
    people: list[Person],
    occasions: list[Occasion],
    people_by_id: dict[str, Person],
) -> None:
    # Horizontal container (not st.columns) so the row stays one line on phones.
    row = st.container(horizontal=True, wrap=False, vertical_alignment="top", gap="small")
    with row:
        bought = st.checkbox(
            "Purchased",
            value=idea.purchased,
            key=f"buy-{idea.idea_id}",
            label_visibility="collapsed",
            width="content",
        )
        title = f":gray[~~{idea.title}~~]" if idea.purchased else f"**{idea.title}**"
        sub = idea_subline(idea, people_by_id)
        st.markdown(title + (f"  \n:gray[{sub}]" if sub else ""), width="stretch")
        archive = not idea.purchased and st.button(
            ":material/archive:",
            key=f"arch-{idea.idea_id}",
            help="Archive this idea (moves it to Archived gifts)",
            type="tertiary",
            width="content",
        )
    if bought != idea.purchased:
        store.upsert_idea(
            set_purchased(idea, purchased=bought, occasion_id=occasion.occasion_id, year=year)
        )
        st.rerun()
    if archive:
        archive_idea(store, idea, people=people, occasions=occasions)
        st.rerun()


def _add_idea_form(store: GiftStore, recipient: Person, askable: list[Person]) -> None:
    with st.form(f"add-{recipient.person_id}", clear_on_submit=True, border=False):
        with st.container(horizontal=True, wrap=False, vertical_alignment="bottom"):
            title = st.text_input(
                "New idea",
                placeholder="Add a gift idea…",
                label_visibility="collapsed",
                width="stretch",
            )
            submitted = st.form_submit_button("Add", type="primary", width="content")
        with st.expander("＋ link · ask someone"):
            link = st.text_input("Link", placeholder="https://…")
            ask = st.multiselect(
                "Ask for advice",
                [p for p in askable if p.person_id != recipient.person_id],
                format_func=lambda p: p.name,
                placeholder="Who might know what they want?",
            )
        if submitted and title.strip():
            store.upsert_idea(
                Idea(
                    idea_id="",
                    title=title.strip(),
                    recipient_id=recipient.person_id,
                    link=link.strip(),
                    ask_from_person_ids=tuple(p.person_id for p in ask),
                )
            )
            st.rerun()


def _recipient_card(recipient: Person, ideas: list[Idea], **ctx) -> None:
    occasion: Occasion = ctx["occasion"]
    year: int = ctx["year"]
    people_by_id: dict[str, Person] = ctx["people_by_id"]
    end = occasion_end_date(occasion=occasion, person=recipient, year=year)
    tag = status_tag(recipient, ideas, end=end, today=ctx["today"], year=year)
    with st.container(border=True, key=f"card-{recipient.person_id}"):
        st.markdown(card_header_html(recipient, tag), unsafe_allow_html=True)
        meta = card_meta(recipient, ideas, occasion=occasion, year=year, people_by_id=people_by_id)
        st.markdown(f'<div class="gm-meta">{html.escape(meta)}</div>', unsafe_allow_html=True)
        if ideas:
            st.progress(sum(i.purchased for i in ideas) / len(ideas))
        else:
            st.markdown(":gray[_No ideas yet._]")
        for idea in ideas:
            _idea_row(
                idea,
                store=ctx["store"],
                occasion=occasion,
                year=year,
                people=ctx["people"],
                occasions=ctx["occasions"],
                people_by_id=people_by_id,
            )
        _add_idea_form(ctx["store"], recipient, ctx["askable"])


def _history(store: GiftStore, people: list[Person], occasions: list[Occasion]) -> None:
    st.subheader("Gift history")
    people_by_id = {p.person_id: p for p in people}
    occ_by_id = {o.occasion_id: o for o in occasions}
    pick = st.selectbox(
        "Recipient", [None, *people], format_func=lambda p: p.name if p else "Everyone"
    )
    rows = store.list_archived_gifts(recipient_id=pick.person_id if pick else None)
    rows.sort(key=lambda g: (g.given_on or date.min, g.year or 0), reverse=True)
    if not rows:
        st.caption("Nothing archived yet. Purchased gifts land here after the occasion passes.")
        return
    st.dataframe(
        [
            {
                "Given on": g.given_on.isoformat() if g.given_on else "",
                "For": people_by_id[g.recipient_id].name if g.recipient_id in people_by_id else "?",
                "Occasion": f"{occ_by_id[g.occasion_id].name} {g.year or ''}".strip()
                if g.occasion_id in occ_by_id
                else "",
                "What": g.what,
                "From": ", ".join(
                    people_by_id[p].name for p in g.from_person_ids if p in people_by_id
                ),
                "Status": "Given" if g.purchased else "Archived idea",
                "Notes": g.notes,
            }
            for g in rows
        ],
        hide_index=True,
        use_container_width=True,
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
        st.warning("No active occasions. Add one in Notion → [GLM] Occasions.")
        st.stop()
    occasion, year = _sidebar(occasions, people, today, store, settings)

    recipients = recipients_for_occasion(people, occasion)
    grouped = board_ideas(ideas, occasion_id=occasion.occasion_id, year=year)
    head = st.columns([0.6, 0.4], vertical_alignment="center")
    head[0].title(f"{occasion.name} {year}")
    countdown = header_countdown(occasion, recipients, year=year, today=today)
    if countdown:
        head[1].markdown(
            f'<div style="text-align:right"><span class="gm-count">{html.escape(countdown)}'
            "</span></div>",
            unsafe_allow_html=True,
        )
    st.markdown(stats_html(board_stats(recipients, grouped)), unsafe_allow_html=True)

    if not recipients:
        st.info(
            f"Nobody is set up for {occasion.name}. In Notion → [GLM] People, add "
            f"{occasion.name} to someone's Occasions."
        )
    ctx = {
        "store": store,
        "occasion": occasion,
        "year": year,
        "today": today,
        "people": people,
        "occasions": occasions,
        "people_by_id": {p.person_id: p for p in people},
        "askable": [p for p in people if p.askable_for_wish_list and not p.is_group],
    }
    # One st.columns row per pair, so phones (where columns stack) keep the same order.
    for start in range(0, len(recipients), 2):
        cols = st.columns(2, gap="medium")
        for col, recipient in zip(cols, recipients[start : start + 2], strict=False):
            with col:
                _recipient_card(recipient, grouped.get(recipient.person_id, []), **ctx)

    _history(store, store.list_people(active_only=False), store.list_occasions(active_only=False))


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
    nav.run()


if __name__ == "__main__":
    main()
