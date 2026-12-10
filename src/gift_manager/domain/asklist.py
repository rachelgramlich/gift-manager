"""Ask list: pick who you're asking, get a plain-text list of your wish-list ideas to send them.

Read-only. An idea is listed when anyone you picked is under its "Ask from"; picking a group also
matches its members. Ideas you've already bought are left out.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

from gift_manager.domain.board import shows_ask_from
from gift_manager.models import Idea, Occasion, Person


@dataclass(frozen=True)
class AskOptions:
    notes: bool = True
    prices: bool = True
    links: bool = True


def wish_owners(people: list[Person]) -> list[Person]:
    """Whose wish lists the page can export: you, and the active groups you're in."""
    return [p for p in people if p.active and shows_ask_from(p, people)]


def asked_ids(picked: list[str], people: list[Person]) -> set[str]:
    """The picked people, plus the members of any picked group."""
    by_id = {p.person_id: p for p in people}
    ids = set(picked)
    for pid in picked:
        person = by_id.get(pid)
        if person and person.is_group:
            ids.update(person.member_ids)
    return ids


def matching_ideas(
    ideas: list[Idea],
    people: list[Person],
    *,
    asking: list[str],
    wishes_for: list[str],
    occasion_id: str | None = None,
    include_unassigned: bool = False,
) -> list[Idea]:
    """Open ideas on the chosen wish lists that could be suggested to the people asked."""
    ids = asked_ids(asking, people)
    rows = []
    for idea in ideas:
        if idea.purchased or idea.recipient_id not in wishes_for:
            continue
        if occasion_id and idea.occasion_id not in (None, occasion_id):
            continue
        if ids.intersection(idea.ask_from_person_ids) or (
            include_unassigned and not idea.ask_from_person_ids
        ):
            rows.append(idea)
    return sorted(rows, key=lambda i: (i.added_at, i.title.lower()), reverse=True)


def intro_line(occasion: Occasion | None, *, group: bool) -> str:
    who = "us" if group else "me"
    when = f" this {occasion.name}" if occasion else ""
    return f"Here are a few ideas for {who}{when}:"


# Ad and analytics junk that shop links pick up from social posts and emails. Anything else
# (color, size, variant, ...) can change which product you get, so it stays.
_TRACKING = re.compile(
    r"^(utm_.*|fb_.*|fbclid|gclid|gbraid|wbraid|dclid|msclkid|ttclid|twclid|igshid|igsh|"
    r"mc_.*|media_type|_ga|_gl|yclid|cmpid|ref_?src|spm|srsltid|aem_.*|campaign.*)$",
    re.IGNORECASE,
)


def clean_link(link: str) -> str:
    """Drop tracking parameters from a link, keeping the rest of it exactly as typed."""
    base, sep, rest = link.partition("?")
    if not sep:
        return link
    query, hash_sep, fragment = rest.partition("#")
    kept = [
        part for part in query.split("&") if part and not _TRACKING.match(part.split("=", 1)[0])
    ]
    out = base + ("?" + "&".join(kept) if kept else "")
    return out + hash_sep + fragment if fragment else out


def _price(idea: Idea, options: AskOptions) -> str:
    return f" (${idea.price:,.0f})" if options.prices and idea.price is not None else ""


def _link(idea: Idea, options: AskOptions) -> str:
    """The cleaned link, or "" when links are off or it isn't a web address."""
    if not (options.links and idea.link):
        return ""
    link = clean_link(idea.link.strip())
    return link if link.lower().startswith(("http://", "https://")) else ""


def format_idea(idea: Idea, options: AskOptions) -> str:
    """Plain-text fallback for one idea: bullet title, then note and link on their own lines.

    No indentation: messaging apps and some paste targets strip leading spaces. A blank line
    between ideas keeps each note and link under its own title.
    """
    lines = [f"• {idea.title}{_price(idea, options)}"]
    if options.notes and idea.notes:
        lines.append(idea.notes)
    if link := _link(idea, options):
        lines.append(link)
    return "\n".join(lines)


Section = tuple[str | None, list[Idea]]


def sections(ideas: list[Idea], owners: list[Person]) -> list[Section]:
    """Split ideas by whose wish list they're on, in the order of `owners` (Me, then groups).

    Headings (the owner's name) appear only when more than one wish list has ideas; with just one
    the list stays unlabelled, as before.
    """
    out = [(o.name, [i for i in ideas if i.recipient_id == o.person_id]) for o in owners]
    out = [(name, rows) for name, rows in out if rows]
    if len(out) <= 1:
        return [(None, [i for _, rows in out for i in rows])] if out else []
    return out


def format_list(intro: str, groups: list[Section], options: AskOptions) -> str:
    """Plain text for pasting where rich text isn't kept: intro, then a bullet block per idea."""
    blocks = [intro.strip()] if intro.strip() else []
    for heading, ideas in groups:
        if heading:
            blocks.append(heading)
        blocks.extend(format_idea(i, options) for i in ideas)
    return "\n\n".join(blocks)


def format_idea_html(idea: Idea, options: AskOptions) -> str:
    """One list item: the title links to the idea's page, with the note on the line below."""
    title = html.escape(idea.title)
    if link := _link(idea, options):
        title = f'<a href="{html.escape(link, quote=True)}">{title}</a>'
    item = title + html.escape(_price(idea, options))
    if options.notes and idea.notes:
        item += "<br>" + html.escape(idea.notes).replace("\n", "<br>")
    return f"<li>{item}</li>"


def format_list_html(intro: str, groups: list[Section], options: AskOptions) -> str:
    """Rich text for email and messages: intro, then a bulleted list with linked item names."""
    parts = [f"<p>{html.escape(intro.strip())}</p>"] if intro.strip() else []
    for heading, ideas in groups:
        if heading:
            parts.append(f"<p><b>{html.escape(heading)}</b></p>")
        items = "".join(format_idea_html(i, options) for i in ideas)
        parts.append(f"<ul>{items}</ul>")
    return "".join(parts)
