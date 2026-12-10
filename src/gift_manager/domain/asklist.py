"""Ask list: pick who you're asking, get a plain-text list of your wish-list ideas to send them.

Read-only. An idea is listed when anyone you picked is under its "Ask from"; picking a group also
matches its members. Ideas you've already bought are left out.
"""

from __future__ import annotations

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


def format_idea(idea: Idea, options: AskOptions) -> str:
    price = f" (${idea.price:,.0f})" if options.prices and idea.price is not None else ""
    lines = [f"{idea.title}{price}"]
    # No indentation: messaging apps and some paste targets strip leading spaces. A blank line
    # between ideas keeps each note and link under its own title.
    if options.notes and idea.notes:
        lines.append(idea.notes)
    if options.links and idea.link:
        lines.append(clean_link(idea.link))
    return "\n".join(lines)


def format_list(intro: str, ideas: list[Idea], options: AskOptions) -> str:
    """Plain text for pasting into a message: intro, then a block per idea, blank lines between."""
    blocks = [format_idea(i, options) for i in ideas]
    return "\n\n".join([intro.strip(), *blocks]) if intro.strip() else "\n\n".join(blocks)
