"""Gift Manager — season board (run: just ui)."""

from __future__ import annotations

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
from gift_manager.domain.season import days_until, occasion_end_date, season_is_open
from gift_manager.feedback import feedback_enabled, submit_feedback
from gift_manager.models import Idea, Occasion, Person
from gift_manager.store.base import GiftStore
from gift_manager.store.factory import get_store
from gift_manager.ui.auth import require_login

NOTION_HUB_URL = "https://app.notion.com/p/425eab9e05398143a195c4548b6b5aaa"


@st.cache_resource
def _store() -> GiftStore:
    return get_store()


def _today(tz: str) -> date:
    return datetime.now(ZoneInfo(tz)).date()


def _status_badge(end: date | None, today: date, year: int) -> str:
    if end is None:
        return (
            ":gray-badge[No date]"
            if season_is_open(end=None, today=today, year=year)
            else (":gray-badge[Past]")
        )
    days = days_until(end, today) or 0
    if days < 0:
        return f":gray-badge[Past · {end:%b %-d}]"
    if days == 0:
        return ":red-badge[Today!]"
    color = "orange" if days <= 14 else "green"
    return f":{color}-badge[{days} days · {end:%b %-d}]"


def next_occasion_index(occasions: list[Occasion], people: list[Person], today: date) -> int:
    """Index of the occasion coming up soonest for anyone on its list (wraps into next year)."""

    def soonest(occ: Occasion) -> int:
        best = 10_000
        for person in recipients_for_occasion(people, occ.occasion_id) or [Person("", "")]:
            for year in (today.year, today.year + 1):
                end = occasion_end_date(occasion=occ, person=person, year=year)
                if end and end >= today:
                    best = min(best, (end - today).days)
                    break
        return best

    if not occasions:
        return 0
    return min(range(len(occasions)), key=lambda i: soonest(occasions[i]))


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _names(ids: tuple[str, ...], people_by_id: dict[str, Person]) -> str:
    return ", ".join(people_by_id[i].name for i in ids if i in people_by_id)


def _sidebar(
    occasions: list[Occasion], people: list[Person], today: date, store: GiftStore, settings
) -> tuple:
    with st.sidebar:
        if settings.demo_mode:
            st.info("Demo mode: sample data, nothing is saved to Notion.")
        occasion = st.selectbox(
            "Occasion",
            occasions,
            index=next_occasion_index(occasions, people, today),
            format_func=lambda o: o.name,
        )
        year = int(st.number_input("Year", 2000, 2100, value=today.year, step=1))
        if st.button("Close past seasons", use_container_width=True):
            n = run_season_closes(store, today=today)
            st.toast(f"Archived {n} gift(s)." if n else "Nothing to close.")
        st.caption(f"Today: {today:%a %b %-d, %Y} · {settings.timezone}")
        st.link_button("Open Notion hub", NOTION_HUB_URL, use_container_width=True)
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
        if settings.require_auth and st.user.is_logged_in:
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
    cols = st.columns([0.08, 0.8, 0.12], vertical_alignment="center")
    bought = cols[0].checkbox(
        "Purchased", value=idea.purchased, key=f"buy-{idea.idea_id}", label_visibility="collapsed"
    )
    if bought != idea.purchased:
        store.upsert_idea(
            set_purchased(idea, purchased=bought, occasion_id=occasion.occasion_id, year=year)
        )
        st.rerun()
    title = f"~~{idea.title}~~" if idea.purchased else f"**{idea.title}**"
    if idea.link:
        title += f" · [link]({idea.link})"
    extras = []
    if idea.purchased:
        extras.append(":green[purchased]")
    if idea.ask_from_person_ids:
        extras.append(f"ask {_names(idea.ask_from_person_ids, people_by_id)}")
    if idea.notes:
        extras.append(idea.notes)
    cols[1].markdown(title + ("  \n:gray[" + " · ".join(extras) + "]" if extras else ""))
    if not idea.purchased and cols[2].button(
        ":material/archive:",
        key=f"arch-{idea.idea_id}",
        help="Archive this idea (moves it to Archived gifts)",
        type="tertiary",
    ):
        archive_idea(store, idea, people=people, occasions=occasions)
        st.rerun()


def _add_idea_form(store: GiftStore, recipient: Person, askable: list[Person]) -> None:
    with st.form(f"add-{recipient.person_id}", clear_on_submit=True, border=False):
        top = st.columns([0.78, 0.22], vertical_alignment="bottom")
        title = top[0].text_input(
            "New idea", placeholder="Add a gift idea…", label_visibility="collapsed"
        )
        submitted = top[1].form_submit_button("Add", use_container_width=True)
        more = st.columns(2)
        link = more[0].text_input(
            "Link", placeholder="Link (optional)", label_visibility="collapsed"
        )
        ask = more[1].multiselect(
            "Ask for advice",
            [p for p in askable if p.person_id != recipient.person_id],
            format_func=lambda p: p.name,
            placeholder="Ask someone? (optional)",
            label_visibility="collapsed",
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
    today: date = ctx["today"]
    people_by_id: dict[str, Person] = ctx["people_by_id"]
    end = occasion_end_date(occasion=occasion, person=recipient, year=year)
    bought = sum(i.purchased for i in ideas)
    with st.container(border=True):
        label = ("👥 " if recipient.is_group else "") + recipient.name
        if recipient.is_self:
            label += " · wish list"
        st.markdown(f"#### {label} &nbsp; {_status_badge(end, today, year)}")
        sub = [f"{bought} bought · {_plural(len(ideas) - bought, 'idea')}"]
        if recipient.is_group and recipient.member_ids:
            sub.append("Members: " + _names(recipient.member_ids, people_by_id))
        st.caption(" · ".join(sub))
        if not ideas:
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

    st.title(f"{occasion.name} {year}")
    recipients = recipients_for_occasion(people, occasion.occasion_id)
    grouped = board_ideas(ideas, occasion_id=occasion.occasion_id, year=year)
    total = sum(len(grouped.get(r.person_id, [])) for r in recipients)
    bought = sum(i.purchased for r in recipients for i in grouped.get(r.person_id, []))
    st.caption(
        f"{_plural(len(recipients), 'recipient')} · {bought} bought · "
        f"{_plural(total - bought, 'idea')} to go"
    )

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
    cols = st.columns(2, gap="medium")
    for n, recipient in enumerate(recipients):
        with cols[n % 2]:
            _recipient_card(recipient, grouped.get(recipient.person_id, []), **ctx)

    st.divider()
    _history(store, store.list_people(active_only=False), store.list_occasions(active_only=False))


def main() -> None:
    st.set_page_config(page_title="Gift Manager", page_icon="🎁", layout="wide")
    require_login(get_settings())
    nav = st.navigation(
        [
            st.Page(board_page, title="Season board", icon="🎁", default=True),
            st.Page(Path(__file__).with_name("setup_page.py"), title="Setup", icon="🧭"),
        ]
    )
    nav.run()


if __name__ == "__main__":
    main()
