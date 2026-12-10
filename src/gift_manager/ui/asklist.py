"""Ask list page: pick who you're asking, tick ideas, copy a list to send them."""

from __future__ import annotations

import html
import json
from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components

from gift_manager.domain.asklist import (
    AskOptions,
    clean_link,
    format_list,
    format_list_html,
    intro_line,
    matching_ideas,
    sections,
    wish_owners,
)
from gift_manager.models import Idea, Occasion, Person
from gift_manager.store.base import GiftStore

# Copy needs the browser clipboard, which Streamlit has no button for. It runs inside a small
# iframe on a click; execCommand works there where navigator.clipboard is often blocked. The copy
# event carries both rich text (bulleted list, linked item names) and a plain-text fallback, so
# links survive a paste into email or Notes, and plain-text apps still get readable text.
_COPY_HTML = """
<style>
  body {{ margin: 0; font-family: "Source Sans 3", "Source Sans Pro", sans-serif; display: grid;
    grid-template-columns: 1fr 1fr; gap: 16px; }}
  .btn {{ box-sizing: border-box; display: flex; align-items: center; justify-content: center;
    background: #3461c1; color: #fff; border: 0; border-radius: 10px; padding: 0 20px;
    height: 40px; font: 700 15px "Source Sans 3", "Source Sans Pro", sans-serif; cursor: pointer;
    text-decoration: none; }}
  .alt {{ background: #fff; color: #3461c1; border: 1px solid #3461c1; }}
  .off {{ opacity: .45; pointer-events: none; }}
</style>
<button class="btn" id="copy">📋 Copy list</button>
<a class="btn alt {email_off}" id="mail" href="{mailto}" target="_blank">✉️ Email</a>
<script>
  const text = {text};
  const rich = {rich};
  const copy = (done) => {{
    const onCopy = (e) => {{
      e.clipboardData.setData("text/html", rich);
      e.clipboardData.setData("text/plain", text);
      e.preventDefault();
    }};
    document.addEventListener("copy", onCopy);
    let ok = false;
    try {{ ok = document.execCommand("copy"); }} catch (e) {{}}
    document.removeEventListener("copy", onCopy);
    if (!ok && navigator.clipboard) {{
      const item = window.ClipboardItem && new ClipboardItem({{
        "text/html": new Blob([rich], {{ type: "text/html" }}),
        "text/plain": new Blob([text], {{ type: "text/plain" }}),
      }});
      (item ? navigator.clipboard.write([item]) : Promise.reject())
        .catch(() => navigator.clipboard.writeText(text));
    }}
  }};
  const flash = (el, msg, label) => {{
    el.textContent = msg;
    setTimeout(() => el.textContent = label, 2500);
  }};
  const c = document.getElementById("copy");
  c.onclick = () => {{ copy(); flash(c, "✓ Copied!", "📋 Copy list"); }};
  // A mailto: link can only carry plain text, which loses the links. So Email copies the rich
  // list first and opens a blank message with the subject; paste it into the body.
  const m = document.getElementById("mail");
  m.addEventListener("click", () => {{ copy(); flash(m, "✓ Copied, paste in email", "✉️ Email"); }});
</script>
"""


def _idea_row(idea: Idea, key: str) -> bool:
    with st.container(key=f"asklistrow-{key}"):
        return _idea_row_body(idea, key)


def _idea_row_body(idea: Idea, key: str) -> bool:
    cols = st.columns([0.8, 0.2], vertical_alignment="top")
    # Note and link each on their own line, so a long link never runs into the note.
    sub = "<br>".join(
        html.escape(x) for x in (idea.notes, clean_link(idea.link).removeprefix("https://")) if x
    )
    price = f"${idea.price:,.0f}" if idea.price is not None else ""
    with cols[0]:
        on = st.checkbox(idea.title, value=True, key=key)
        if sub:
            st.markdown(f'<div class="gm-hist-sub">{sub}</div>', unsafe_allow_html=True)
    cols[1].markdown(
        f'<div style="text-align:right;font-weight:600">{price}</div>', unsafe_allow_html=True
    )
    return on


def ask_list_page(
    store: GiftStore, occasions: list[Occasion], people: list[Person], default_occasion: int
) -> None:
    st.title("📤 Ask list")
    st.caption(
        "Pick who you're asking. Get a list of your wish-list ideas to paste into a text or email."
    )
    ideas = store.list_ideas()
    askable = [p for p in people if p.active and p.askable_for_wish_list and not p.is_self]
    owners = wish_owners(people)
    if not askable or not owners:
        st.info("Add people who can be asked (People page) and mark yourself with “Is self”.")
        return
    names = {p.person_id: p.name for p in people}
    occ_by_id = {o.occasion_id: o for o in occasions}
    occ_ids = [*occ_by_id, None]

    left, right = st.columns(2, gap="large")
    with left, st.container(border=True, key="card-ask-who"):
        st.subheader("1 · Who are you asking?")
        asking = st.pills(
            "Ask from",
            [p.person_id for p in askable],
            selection_mode="multi",
            format_func=lambda pid: names[pid] + (" · group" if pid_is_group(pid, people) else ""),
            key="asklist-askfrom",
            help="The same people and groups as “Ask from” on a gift idea.",
        )
        wishes = st.pills(
            "Wishes for",
            [p.person_id for p in owners],
            selection_mode="multi",
            default=[p.person_id for p in owners if p.is_self],
            format_func=lambda pid: names[pid],
            key="asklist-wishes-askfrom",
            help="Whose list to read from: yours, or a group you're in.",
        )
        occ_id = st.pills(
            "Occasion",
            occ_ids,
            selection_mode="single",
            default=occasions[default_occasion].occasion_id,
            format_func=lambda oid: occ_by_id[oid].name if oid else "Any",
            key="asklist-occ-askfrom",
            help="Ideas tagged with another occasion are left out. “Any” skips this filter.",
        )
        st.markdown("Put in the message")
        with st.container(horizontal=True):
            options = AskOptions(
                notes=st.checkbox("Notes", value=True, key="asklist-notes"),
                prices=st.checkbox("Prices", value=True, key="asklist-prices"),
                links=st.checkbox("Links", value=True, key="asklist-links"),
            )
        unassigned = st.toggle(
            "Also include ideas with no one under Ask from", key="asklist-unassigned"
        )

        found = matching_ideas(
            ideas,
            people,
            asking=asking or [],
            wishes_for=wishes or [],
            occasion_id=occ_id,
            include_unassigned=unassigned,
        )

    chosen: list[Idea] = []
    with left, st.container(border=True, key="card-ask-ideas"):
        st.subheader("2 · Choose ideas")
        if not found:
            st.caption(
                "Pick at least one person above to see matching ideas."
                if not asking and not unassigned
                else "No open ideas match. Bought ideas are left out."
            )
        for heading, rows in sections(found, owners):
            if heading:
                st.markdown(f"**{html.escape(heading)}**")
            for idea in rows:
                if _idea_row(idea, f"asklist-pick-{idea.idea_id}"):
                    chosen.append(idea)
        if found:
            st.caption(f"{len(chosen)} of {len(found)} in the message")

    with right, st.container(border=True, key="card-ask-copy"):
        st.subheader("3 · Copy and send")
        wants_group = any(p.is_group for p in owners if p.person_id in (wishes or []))
        intro = st.text_input(
            "Opening line (you can edit)",
            value=intro_line(occ_by_id.get(occ_id), group=wants_group),
            key=f"asklist-intro-{occ_id}-{int(wants_group)}",
        )
        groups = sections(chosen, owners)
        text = format_list(intro, groups, options)
        rich = format_list_html(intro, groups, options)
        st.markdown(f'<div class="gm-ask-preview">{rich}</div>', unsafe_allow_html=True)
        copy_html = _COPY_HTML.format(
            text=json.dumps(text),
            rich=json.dumps(rich),
            mailto=f"mailto:?subject={quote('Gift ideas')}",
            email_off="" if chosen else "off",
        )
        components.html(copy_html, height=44)
        st.caption(
            "Email opens a blank message with the list copied. Paste it in to keep the links."
        )


def pid_is_group(person_id: str, people: list[Person]) -> bool:
    return any(p.person_id == person_id and p.is_group for p in people)
