from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

import streamlit as st

from gift_list_hub.config import get_settings
from gift_list_hub.domain.board import group_items_by_person, people_for_occasion, run_season_closes
from gift_list_hub.domain.season import occasion_end_date, season_is_open
from gift_list_hub.models import CurrentItem
from gift_list_hub.store.factory import get_store

st.set_page_config(page_title="Gift List Hub", layout="wide")
st.title("Gift List Hub")


@st.cache_resource
def _store():
    return get_store()


def main() -> None:
    store = _store()
    settings = get_settings()
    today = datetime.now(ZoneInfo(settings.timezone)).date()
    occasions = store.list_occasions()
    people = store.list_people()
    mappings = store.list_person_occasions()

    with st.sidebar:
        st.subheader("Season")
        occ_names = {o.occasion_id: o.name for o in occasions}
        occasion_labels = [o.name for o in occasions]
        if not occasion_labels:
            st.warning("No occasions in store. Run `just init-local-data` or connect Notion.")
            return
        selected_name = st.selectbox("Occasion", occasion_labels)
        occasion = next(o for o in occasions if o.name == selected_name)
        year = st.number_input("Year", min_value=2000, max_value=2100, value=today.year, step=1)
        if st.button("Close past seasons"):
            n = run_season_closes(
                store,
                today=today,
                people=people,
                occasions=occasions,
                mappings=mappings,
            )
            st.success(f"Closed {n} season bucket(s).")
            st.rerun()
        st.caption(f"Timezone: {settings.timezone}")

    run_season_closes(
        store,
        today=today,
        people=people,
        occasions=occasions,
        mappings=mappings,
    )

    roster = people_for_occasion(mappings, people, occasion.occasion_id)
    items = store.list_current_items(occasion_id=occasion.occasion_id, year=int(year))
    grouped = group_items_by_person(items)

    st.subheader(f"{occasion.name} {year}")
    for person in roster:
        end = occasion_end_date(occasion=occasion, person=person, year=int(year))
        open_badge = "open" if season_is_open(end=end, today=today) else "past"
        end_label = end.isoformat() if end else "no date"
        header = f"**{person.name}** · season {open_badge} · ends {end_label}"
        with st.expander(header, expanded=True):
            if person.preferences:
                st.caption(person.preferences)
            person_items = grouped.get(person.person_id, [])
            if not person_items:
                st.write("_No ideas yet._")
            for item in person_items:
                cols = st.columns([0.08, 0.62, 0.3])
                purchased = cols[0].checkbox(
                    "✓",
                    value=item.purchased,
                    key=f"buy-{item.item_id}",
                    label_visibility="collapsed",
                )
                if purchased != item.purchased:
                    store.upsert_current_item(
                        CurrentItem(
                            **{**item.__dict__, "purchased": purchased},
                        )
                    )
                    st.rerun()
                cols[1].markdown(f"**{item.title}**" + (" · purchased" if item.purchased else ""))
                if item.link:
                    cols[2].markdown(f"[link]({item.link})")
            new_idea = st.text_input("Add idea", key=f"new-{person.person_id}")
            if st.button("Save idea", key=f"save-{person.person_id}") and new_idea.strip():
                store.upsert_current_item(
                    CurrentItem(
                        item_id="",
                        title=new_idea.strip(),
                        person_id=person.person_id,
                        occasion_id=occasion.occasion_id,
                        year=int(year),
                    )
                )
                st.rerun()

    st.divider()
    st.subheader("Gift history")
    person_pick = st.selectbox("Person", ["Everyone"] + [p.name for p in people])
    pid = None
    if person_pick != "Everyone":
        pid = next(p.person_id for p in people if p.name == person_pick)
    history = store.list_gifts_given(person_id=pid)
    history.sort(key=lambda g: (g.given_on or date.min), reverse=True)
    for row in history:
        when = row.given_on.isoformat() if row.given_on else "?"
        occ = occ_names.get(row.occasion_id, "?")
        st.write(f"**{when}** · {occ} {row.year} — {row.what}")


if __name__ == "__main__":
    main()