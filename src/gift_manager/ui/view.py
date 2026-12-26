"""Presentation helpers for the season board (pure functions, unit-tested)."""

from __future__ import annotations

import html
from dataclasses import dataclass
from datetime import date

from gift_manager.domain.board import Upcoming
from gift_manager.domain.season import occasion_end_date, season_is_open
from gift_manager.models import ArchivedGift, Idea, Occasion, Person

# Matches .streamlit/config.toml and the approved mockup.
CSS = """
<style>
  [class*="st-key-card-"], [class*="st-key-stats"] .gm-stat {
    background: #ffffff; border-radius: 14px;
  }
  [class*="st-key-card-"] { box-shadow: 0 1px 3px rgba(30, 50, 100, .07); }
  .gm-head { display: flex; align-items: center; gap: 10px; margin-bottom: 2px; }
  /* Streamlit pulls markdown up with a -1rem margin, which clips the avatar in a row. */
  [data-testid="stMarkdownContainer"]:has(> .gm-head) { margin-bottom: 0 !important; }
  .gm-avatar { width: 34px; height: 34px; border-radius: 50%; flex: none; display: grid;
    place-items: center; background: #e1e9fb; color: #3461c1; font-weight: 700; font-size: 14px; }
  .gm-name { font-size: 18px; font-weight: 700; flex: 1; color: #1e2f55; }
  .gm-tag { font-size: 12px; font-weight: 600; padding: 3px 9px; border-radius: 999px;
    white-space: nowrap; }
  .gm-tag.blue { background: #e1e9fb; color: #3461c1; }
  .gm-tag.orange { background: #fbe4da; color: #b4532a; }
  .gm-tag.gray { background: #eef2fa; color: #5d6e93; }
  .gm-meta { color: #5d6e93; font-size: 13px; margin: 0 0 4px 44px; }
  .gm-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .gm-stats { display: flex; flex-wrap: wrap; gap: 12px; margin: 4px 0 18px; }
  .gm-stat { background: #fff; border: 1px solid #bccdee; border-radius: 12px;
    padding: 10px 16px; min-width: 130px; flex: 1 1 130px; max-width: 170px; }
  .gm-stat b { display: block; font-size: 24px; color: #1e2f55; line-height: 1.2; }
  .gm-stat span { color: #5d6e93; font-size: 12px; }
  .gm-count { display: inline-block; background: #3461c1; color: #fff; font-weight: 700;
    padding: 8px 14px; border-radius: 10px; font-size: 15px; }
  .gm-brand { font-size: 20px; font-weight: 700; color: #1e2f55; }
  .gm-brand-sub { color: #5d6e93; font-size: 13px; margin-bottom: 8px; }
  .st-key-occasion button[aria-checked="true"],
  [class*="-askfrom"] button[aria-checked="true"],
  [class*="-askfrom"] button[aria-pressed="true"] {
    background: #3461c1 !important; border-color: #3461c1 !important; color: #fff !important;
  }
  .st-key-occasion button[aria-checked="true"] p,
  [class*="-askfrom"] button[aria-checked="true"] p,
  [class*="-askfrom"] button[aria-pressed="true"] p { color: #fff !important; font-weight: 600; }
  [data-testid="stProgressBarTrack"] { background: #e1e9fb; }
  /* "Ask from" chips wrap instead of scrolling sideways, so every name shows on a phone. */
  [class*="-askfrom"] [role="toolbar"] {
    flex-wrap: wrap !important; overflow: visible !important; mask-image: none !important;
  }
  [class*="st-key-card-"] [data-testid="stExpander"] details {
    border: none; background: transparent;
  }
  [class*="st-key-card-"] [data-testid="stExpander"] summary {
    padding: 0 0 2px; font-size: 13px; color: #5d6e93;
  }
  .gm-peek { color: #5d6e93; font-size: 13px; white-space: nowrap; overflow: hidden;
    text-overflow: ellipsis; margin: 2px 0 2px; }
  [class*="st-key-toggle-"] button { background: #e1e9fb; border-color: #e1e9fb; color: #3461c1;
    font-weight: 600; justify-content: flex-start; }
  [class*="st-key-toggle-"] button p { font-weight: 600; }
  [class*="st-key-meta-"] .gm-meta { margin-top: 0; margin-bottom: 0; }
  [class*="st-key-meta-"] { margin-top: -0.7rem; }
  [class*="st-key-meta-"] [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
  .gm-cards-h { margin: 22px 0 6px; font-size: 20px; font-weight: 700; color: #1e2f55; }
  .gm-cards-h span { font-size: 13px; font-weight: 400; color: #5d6e93; margin-left: 8px; }
  .st-key-cardlist { background: #ffffff; border-radius: 12px; }
  [class*="st-key-cardrow-"] [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
  [class*="st-key-cardrow-"] { border-bottom: 1px dashed #ccd9f3; padding-bottom: 6px; }
  [class*="st-key-cardrow-"]:last-child { border-bottom: none; }
  .gm-cardname { font-weight: 600; color: #1e2f55; }
  .gm-cardname.sent { text-decoration: line-through; color: #5d6e93; font-weight: 400; }
  .gm-cardsub { color: #5d6e93; font-size: 13px; margin-left: 10px; }
  .gm-done-h { margin: 22px 0 4px; font-size: 13px; text-transform: uppercase;
    letter-spacing: .05em; color: #3b4f80; font-weight: 700; }
  [class*="st-key-donerow-"] { background: #ffffff; border-radius: 12px; }
  .gm-tick { display: inline-grid; place-items: center; width: 20px; height: 20px;
    border-radius: 50%; background: #3461c1; color: #fff; font-size: 12px; margin-right: 4px; }
  [class*="st-key-panel-"] { background: #f4f7fe; }
  /* Streamlit makes horizontal blocks scroll (overflow: auto). A gift with a second line
     ran a few pixels past its row, so every such gift showed its own scrollbar. Rows here
     size to their content instead, so none of them can scroll. */
  [class*="st-key-card-"] [data-testid="stHorizontalBlock"],
  [class*="st-key-donerow-"] [data-testid="stHorizontalBlock"],
  [class*="st-key-cardrow-"], [class*="st-key-donerow-"],
  [class*="st-key-histrow-"] { overflow: visible !important; }
  [class*="st-key-donehead-"] [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
  .st-key-histlist { background: #ffffff; border-radius: 12px; }
  [class*="st-key-histrow-"] [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
  [class*="st-key-histrow-"] { border-bottom: 1px dashed #ccd9f3; padding-bottom: 6px; }
  [class*="st-key-histrow-"]:last-child { border-bottom: none; }
  [class*="st-key-archived-"] { border-top: 1px solid #ccd9f3; padding-top: 10px; }
  .gm-arch-h { margin: 6px 0 0; font-size: 13px; font-weight: 700; color: #3b4f80; }
  .gm-hist-name { font-weight: 600; color: #1e2f55; overflow-wrap: anywhere; }
  .gm-hist-sub { color: #5d6e93; font-size: 13px; overflow-wrap: anywhere; }
  [class*="st-key-personrow-"], [class*="st-key-occrow-"] {
    border-bottom: 1px dashed #ccd9f3; padding-bottom: 6px;
  }
  [class*="st-key-personrow-"]:last-child, [class*="st-key-occrow-"]:last-child {
    border-bottom: none;
  }
  [class*="st-key-personrow-"] [data-testid="stMarkdownContainer"],
  [class*="st-key-occrow-"] [data-testid="stMarkdownContainer"] {
    margin-bottom: 0 !important;
  }
  .gm-inactive { color: #5d6e93; }
  [class*="st-key-asklistrow-"] [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
  .gm-ask-preview { background: #f3f6fd; border-radius: 10px; padding: 12px 16px;
    margin-bottom: 12px; overflow-wrap: anywhere; }
  .gm-ask-preview ul { margin: 8px 0 0; padding-left: 20px; }
  .gm-ask-preview li { margin-bottom: 8px; }
  [class*="st-key-asklistrow-"] { border-top: 1px dashed #ccd9f3; padding-top: 6px; }
  [class*="st-key-idearow-"] [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
  /* "Coming up" strip: one tile per occasion in the next 60 days, swipe sideways. */
  .st-key-strip { overflow-x: auto !important; flex-wrap: nowrap !important;
    padding-bottom: 6px; margin-bottom: 4px; scrollbar-width: thin; }
  .st-key-strip button { min-width: 150px; max-width: 190px; height: 100%; padding: 8px 12px;
    border-radius: 14px; border: 2px solid transparent; background: rgba(255,255,255,.7);
    justify-content: flex-start; text-align: left; align-items: flex-start; }
  .st-key-strip button[kind="primary"] { background: #fff; border-color: #3461c1; }
  .st-key-strip button p { color: #1e2f55 !important; font-size: 13px; line-height: 1.35;
    text-align: left; white-space: normal; }
  .st-key-strip button p strong { font-size: 15.5px; }
  .st-key-strip .stMarkdownColoredText strong { font-size: 11.5px; letter-spacing: .03em; }
  .st-key-strip [class*="-fin"] button { opacity: .6; }
  .gm-later { display: flex; gap: 10px; align-items: center; background: rgba(255,255,255,.65);
    border-radius: 12px; padding: 9px 14px; margin-bottom: 6px; font-size: 14px; color: #1e2f55; }
  .gm-later span { flex: 1; min-width: 0; }
  .gm-later i { display: block; font-style: normal; color: #5d6e93; font-size: 12.5px; }
  .gm-later small { color: #5d6e93; white-space: nowrap; }
  /* "Add idea" floats over every page, clear of Streamlit Cloud's own corner badge. */
  .st-key-quickadd { position: fixed; right: 20px; bottom: 60px; z-index: 100;
    width: auto !important; }
  .st-key-quickadd button { border-radius: 999px; padding: 10px 20px;
    box-shadow: 0 4px 14px rgba(30, 50, 100, .3); }
  .st-key-quickadd button p { font-weight: 700; }
  @media (max-width: 640px) {
    .gm-stat { min-width: 0; flex: 1 1 40%; max-width: none; padding: 8px 12px; }
    .gm-stat b { font-size: 20px; }
    .gm-meta { margin-left: 0; }
  }
</style>
"""


@dataclass(frozen=True)
class Tag:
    label: str
    color: str  # blue | orange | gray


@dataclass(frozen=True)
class Stats:
    recipients: int
    covered: int
    to_cover: int  # recipients other than yourself
    bought: int
    open_ideas: int
    cards_sent: int = 0
    cards_total: int = 0


def plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def initials(person: Person) -> str:
    if person.is_self:
        return "Me"
    if person.is_group:
        return "👥"
    return (person.name.strip()[:1] or "?").upper()


def status_tag(
    person: Person, ideas: list[Idea], *, end: date | None, today: date, year: int
) -> Tag:
    if not season_is_open(end=end, today=today, year=year):
        return Tag("Past", "gray")
    if person.is_self:
        return Tag("Your list", "gray")
    if any(i.purchased for i in ideas):
        return Tag("Covered", "blue")
    return Tag("Needs a gift", "orange")


def board_stats(
    recipients: list[Person], grouped: dict[str, list[Idea]], done_ids: set[str] | None = None
) -> Stats:
    """ "Covered" = bought something for them, or checked them off as done."""
    done_ids = done_ids or set()
    others = [r for r in recipients if not r.is_self]
    rows = [i for r in recipients for i in grouped.get(r.person_id, [])]
    covered = sum(
        r.person_id in done_ids or any(i.purchased for i in grouped.get(r.person_id, []))
        for r in others
    )
    bought = sum(i.purchased for i in rows)
    return Stats(len(recipients), covered, len(others), bought, len(rows) - bought)


def days_away(days: int) -> str:
    if days == 0:
        return "today!"
    if days == 1:
        return "tomorrow"
    return plural(days, "day")


def tile_status(tile: Upcoming) -> str:
    if tile.finished:
        return "done"
    if tile.total == 0:
        return "card to send"
    if tile.person is not None:
        if tile.person.is_self:
            return "your list"
        return "covered" if tile.covered else "needs a gift"
    return f"{tile.covered} of {tile.total} covered"


def _icon(tile: Upcoming) -> str:
    return "🎂" if tile.person is not None else "🎁"


def tile_label(tile: Upcoming, today: date) -> str:
    """Button text for a strip tile: date line, name, then days to go and status."""
    when = f"✓ {tile.when:%a %b %-d}" if tile.finished else f"{tile.when:%a %b %-d}"
    rest = (
        tile_status(tile)
        if tile.finished
        else (f"{days_away((tile.when - today).days)} · {tile_status(tile)}")
    )
    return f":orange[**{when.upper()}**]  \n**{tile.title}**  \n{rest}"


def upcoming_row_html(tile: Upcoming, today: date) -> str:
    days = days_away((tile.when - today).days)
    return (
        f'<div class="gm-later">{_icon(tile)} <span><b>{html.escape(tile.title)}</b>'
        f"<i>{html.escape(tile_status(tile))}</i></span>"
        f"<small>{tile.when:%b %-d} · {days}</small></div>"
    )


def countdown_text(days: int, end: date) -> str:
    if days < 0:
        return f"Passed · {end:%a %b %-d}"
    if days == 0:
        return f"Today! · {end:%a %b %-d}"
    return f"{plural(days, 'day')} to go · {end:%a %b %-d}"


def header_countdown(
    occasion: Occasion, recipients: list[Person], *, year: int, today: date
) -> str:
    """Fixed holidays: one shared date. Birthdays: the next upcoming one in this year."""
    if occasion.date_source == "fixed":
        end = occasion_end_date(occasion=occasion, person=Person("", ""), year=year)
        return countdown_text((end - today).days, end) if end else ""
    upcoming = []
    for person in recipients:
        end = occasion_end_date(occasion=occasion, person=person, year=year)
        if end and end >= today:
            upcoming.append((end, person.name))
    if not upcoming:
        if not any(p.birthday for p in recipients):
            return "Add birthdays in Notion to see dates"
        return "No more birthdays this year" if year <= today.year else ""
    end, name = min(upcoming)
    days = (end - today).days
    when = "today!" if days == 0 else f"in {plural(days, 'day')}"
    return f"Next: {name} {when} · {end:%b %-d}"


def card_meta(
    person: Person,
    ideas: list[Idea],
    *,
    occasion: Occasion,
    year: int,
    people_by_id: dict[str, Person],
) -> str:
    bought = sum(i.purchased for i in ideas)
    parts = [f"{bought} bought · {plural(len(ideas) - bought, 'idea')}"]
    if person.is_group and person.member_ids:
        names = [people_by_id[m].name for m in person.member_ids if m in people_by_id]
        if names:
            parts.insert(0, "Group · " + ", ".join(names))
    end = occasion_end_date(occasion=occasion, person=person, year=year)
    if occasion.date_source == "person_birthday":
        parts.append(f"{end:%b %-d}" if end else "no birthday set")
    elif end and person.birthday:
        # Heads-up when a birthday lands soon after a fixed holiday (e.g. Dec 30 after Dec 25).
        bday = occasion_end_date(
            occasion=Occasion("", "", "person_birthday"), person=person, year=year
        )
        if bday and 0 < (bday - end).days <= 14:
            parts.append(f"birthday {bday:%b %-d} ({plural((bday - end).days, 'day')} later)")
    return " · ".join(parts)


def card_header_html(person: Person, tag: Tag) -> str:
    name = html.escape(person.name) + (" · wish list" if person.is_self else "")
    return (
        f'<div class="gm-head"><div class="gm-avatar">{html.escape(initials(person))}</div>'
        f'<div class="gm-name">{name}</div>'
        f'<span class="gm-tag {tag.color}">{html.escape(tag.label)}</span></div>'
    )


def plural_word(n: int, word: str) -> str:
    return word if n == 1 else word + "s"


def stats_html(stats: Stats) -> str:
    tiles = []
    if stats.recipients:  # no gift tiles on a cards-only occasion
        tiles = [
            (
                str(stats.recipients),
                "gift recipients" if stats.recipients != 1 else "gift recipient",
            ),
            (f"{stats.covered} / {stats.to_cover}", "covered or done"),
            (str(stats.bought), "gifts bought" if stats.bought != 1 else "gift bought"),
            (
                str(stats.open_ideas),
                "ideas still open" if stats.open_ideas != 1 else "idea still open",
            ),
        ]
    if stats.cards_total:
        tiles.append((f"{stats.cards_sent} / {stats.cards_total}", "cards sent"))
    body = "".join(f'<div class="gm-stat"><b>{v}</b><span>{k}</span></div>' for v, k in tiles)
    return f'<div class="gm-stats">{body}</div>'


def idea_subline(idea: Idea, people_by_id: dict[str, Person]) -> str:
    """Markdown for the grey line under an idea title."""
    parts = []
    if idea.purchased:
        parts.append("Bought")
    if idea.link:
        parts.append(f"[link ↗]({idea.link})")
    if idea.price is not None:
        parts.append(f"${idea.price:,.0f}")
    if idea.ask_from_person_ids:
        names = ", ".join(
            people_by_id[p].name for p in idea.ask_from_person_ids if p in people_by_id
        )
        if names:
            parts.append(f":blue-badge[ask {names}]")
    if idea.notes:
        parts.append(idea.notes)
    return " · ".join(parts)


def idea_peek(ideas: list[Idea], limit: int = 3) -> str:
    """One-line preview of open ideas for a collapsed card."""
    open_titles = [i.title for i in ideas if not i.purchased]
    if not ideas:
        return "No ideas yet."
    if not open_titles:
        return "Everything here is bought."
    more = " · …" if len(open_titles) > limit else ""
    return " · ".join(open_titles[:limit]) + more


def existing_ideas_line(ideas: list[Idea], limit: int = 5) -> str:
    """Open ideas someone already has, newest first, so you don't add one twice."""
    rows = sorted((i for i in ideas if not i.purchased), key=lambda i: i.added_at, reverse=True)
    if not rows:
        return "No open ideas yet."
    more = f" · +{len(rows) - limit} more" if len(rows) > limit else ""
    return "Already on the list: " + " · ".join(i.title for i in rows[:limit]) + more


def toggle_label(n_open: int, n_bought: int, is_open: bool) -> str:
    """Matches the card's "N bought · M ideas" counts, e.g. "Show 12 ideas + 4 bought ▾"."""
    if n_open == 0 and n_bought == 0:
        return "Hide ▴" if is_open else "Add ideas ▾"
    parts = [plural(n_open, "idea")] if n_open else []
    if n_bought:
        parts.append(f"{n_bought} bought")
    verb, arrow = ("Hide", "▴") if is_open else ("Show", "▾")
    return f"{verb} {' + '.join(parts)} {arrow}"


def archived_toggle_label(n: int, is_open: bool) -> str:
    return f"Hide {n} archived ▴" if is_open else f"Show {n} archived ▾"


def card_row_html(person: Person, *, sent: bool, when: str, members: str) -> str:
    cls = "gm-cardname sent" if sent else "gm-cardname"
    sub = " · ".join(x for x in (f"Group · {members}" if members else "", when) if x)
    tag = (
        '<span class="gm-tag blue">Sent</span>'
        if sent
        else '<span class="gm-tag orange">To send</span>'
    )
    return (
        '<div style="display:flex;align-items:center;gap:6px">'
        '<span style="color:#9fb4df">✉</span> '
        f'<span class="{cls}">{html.escape(person.name)}</span>'
        f'<span class="gm-cardsub">{html.escape(sub)}</span>'
        f'<span style="flex:1"></span>{tag}</div>'
    )


def _archived_on(stamp: str) -> str:
    try:
        return f"Archived {date.fromisoformat(stamp[:10]):%b %-d, %Y}"
    except ValueError:
        return ""


def archived_row_html(
    gift: ArchivedGift,
    people_by_id: dict[str, Person],
    occ_by_id: dict[str, Occasion],
    *,
    grouped: bool = False,
) -> str:
    """Gift name first, then who it was for, the occasion, when, and status on a second line.

    ``grouped``: already under a person and occasion heading, so leave those two out.
    """
    who = people_by_id[gift.recipient_id].name if gift.recipient_id in people_by_id else ""
    occ = occ_by_id[gift.occasion_id].name if gift.occasion_id in occ_by_id else ""
    occ = f"{occ} {gift.year or ''}".strip() if occ else (str(gift.year) if gift.year else "")
    givers = ", ".join(people_by_id[p].name for p in gift.from_person_ids if p in people_by_id)
    parts = [
        f"For {who}" if who and not grouped else "",
        "" if grouped else occ,
        f"Given {gift.given_on:%b %-d, %Y}" if gift.given_on else "",
        f"From {givers}" if givers else "",
        "" if gift.purchased else "Archived idea",
        _archived_on(gift.archived_at),
        gift.notes,
    ]
    sub = " · ".join(x for x in parts if x)
    return (
        f'<div class="gm-hist-name">{html.escape(gift.what or gift.name or "Gift")}</div>'
        f'<div class="gm-hist-sub">{html.escape(sub)}</div>'
    )


def person_subline(
    person: Person,
    occasions_by_id: dict[str, Occasion],
    people_by_id: dict[str, Person],
) -> str:
    """One line under a name on the People page: birthday, gifts, cards, members, flags."""

    def occ_names(ids: tuple[str, ...]) -> str:
        return ", ".join(occasions_by_id[i].name for i in ids if i in occasions_by_id)

    parts: list[str] = []
    if person.birthday:
        parts.append(f"🎂 {person.birthday:%b %-d}")
    gifts, cards = occ_names(person.occasion_ids), occ_names(person.card_occasion_ids)
    parts.append(f"Gifts: {gifts}" if gifts else "No gift occasions")
    if cards:
        parts.append(f"Cards: {cards}")
    if person.is_group:
        members = ", ".join(people_by_id[m].name for m in person.member_ids if m in people_by_id)
        parts.append(f"Group: {members}" if members else "Group")
    if person.is_self:
        parts.append("You")
    return " · ".join(parts)


def person_row_html(person: Person, sub: str) -> str:
    cls = "gm-hist-name" if person.active else "gm-hist-name gm-inactive"
    tag = "" if person.active else ' <span class="gm-tag gray">Inactive</span>'
    return (
        f'<div class="{cls}">{html.escape(person.name)}{tag}</div>'
        f'<div class="gm-hist-sub">{html.escape(sub)}</div>'
    )
