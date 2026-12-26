"""Season board rules for the v2 model.

* Ideas belong to a recipient (person or group) and are not tied to an occasion until bought.
* Marking an idea purchased stamps it with the selected occasion + year.
* After that occasion's date passes, purchased ideas move to Archived gifts and leave Ideas.
  Unpurchased ideas stay put and show up again on the next occasion board.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import date

from gift_manager.domain.season import occasion_end_date, season_is_open
from gift_manager.models import ArchivedGift, Idea, Occasion, Person
from gift_manager.store.base import GiftStore


def _manual_order(p: Person) -> tuple:
    return (p.sort_order is None, p.sort_order or 0, p.name.lower())


def _sort_for_occasion(rows: list[Person], occasion: Occasion) -> list[Person]:
    """Fixed-date holidays: manual Sort order. Birthdays: calendar date, Sort order breaks ties,
    no birthday last."""
    if occasion.date_source == "person_birthday":
        return sorted(
            rows,
            key=lambda p: (
                p.birthday is None,
                (p.birthday.month, p.birthday.day) if p.birthday else (0, 0),
                *_manual_order(p),
            ),
        )
    return sorted(rows, key=_manual_order)


def recipients_for_occasion(people: list[Person], occasion: Occasion) -> list[Person]:
    """Active people/groups whose Gift occasions include this one."""
    rows = [p for p in people if p.active and occasion.occasion_id in p.occasion_ids]
    return _sort_for_occasion(rows, occasion)


def card_only_for_occasion(people: list[Person], occasion: Occasion) -> list[Person]:
    """Active people who get a card (not a gift) for this occasion. Gift wins if both are set."""
    rows = [
        p
        for p in people
        if p.active
        and occasion.occasion_id in p.card_occasion_ids
        and occasion.occasion_id not in p.occasion_ids
    ]
    return _sort_for_occasion(rows, occasion)


def idea_recipients(people: list[Person]) -> list[Person]:
    """Anyone an idea can be for: board order, then inactive people (e.g. group members)."""
    return sorted(people, key=lambda p: (not p.active, *_manual_order(p)))


def shows_ask_from(recipient: Person, people: list[Person]) -> bool:
    """ "Ask from" is for your own wish list: only on you and on groups you're in."""
    if recipient.is_self:
        return True
    self_ids = {p.person_id for p in people if p.is_self}
    return recipient.is_group and bool(self_ids.intersection(recipient.member_ids))


def done_label(occasion: Occasion, year: int) -> str:
    return f"{occasion.name} {year}"


def is_done(person: Person, occasion: Occasion, year: int) -> bool:
    return done_label(occasion, year) in person.done_for


def _set_label(store: GiftStore, person: Person, label: str, on: bool) -> None:
    labels = [x for x in person.done_for if x != label]
    if on:
        labels.append(label)
    store.set_done_for(person.person_id, tuple(labels))


def set_done(store: GiftStore, person: Person, occasion: Occasion, year: int, done: bool) -> None:
    """Tick/untick a person for one occasion + year; open ideas are left alone."""
    _set_label(store, person, done_label(occasion, year), done)


def everyone_done(recipients: list[Person], occasion: Occasion, year: int) -> bool:
    return bool(recipients) and all(is_done(r, occasion, year) for r in recipients)


def all_finished(gift: list[Person], cards: list[Person], occasion: Occasion, year: int) -> bool:
    """Everyone's gift is ticked Done AND every card is sent (card-only people, plus gift
    people who also get a card). A missing card keeps the occasion open."""
    tracked = [*cards, *(p for p in gift if gets_card(p, occasion))]
    if not gift and not tracked:
        return False
    return all(is_done(p, occasion, year) for p in gift) and all(
        is_card_sent(p, occasion, year) for p in tracked
    )


def is_closed(occasion: Occasion, year: int) -> bool:
    """A holiday you marked done by hand for that year (birthdays use per-person Done)."""
    return str(year) in occasion.closed_for


def set_closed(store: GiftStore, occasion: Occasion, year: int, closed: bool) -> None:
    years = [y for y in occasion.closed_for if y != str(year)]
    if closed:
        years.append(str(year))
    store.set_closed_for(occasion.occasion_id, tuple(years))


def next_occasion_index(occasions: list[Occasion], people: list[Person], today: date) -> int:
    """Index of the occasion coming up soonest (wraps into next year).

    An occasion moves on when its date has passed, when everyone on it is ticked Done and
    every card is sent, or when you mark the holiday itself done (Closed for). Birthdays go
    person by person: a birthday that's past, or ticked Done with its card sent, is skipped.
    """

    def soonest(occ: Occasion) -> int:
        birthday = occ.date_source == "person_birthday"
        recipients = recipients_for_occasion(people, occ)
        cards = card_only_for_occasion(people, occ)
        best = 10_000
        for person in recipients or [Person("", "")]:
            for year in (today.year, today.year + 1):
                end = occasion_end_date(occasion=occ, person=person, year=year)
                if not end or end < today:
                    continue
                if birthday:
                    if all_finished([person], [], occ, year):
                        continue
                elif is_closed(occ, year) or all_finished(recipients, cards, occ, year):
                    continue
                best = min(best, (end - today).days)
                break
        return best

    if not occasions:
        return 0
    return min(range(len(occasions)), key=lambda i: soonest(occasions[i]))


UPCOMING_DAYS = 60


@dataclass(frozen=True)
class Upcoming:
    """One tile on the "coming up" strip: a holiday, or one person's birthday."""

    occasion: Occasion
    year: int
    when: date
    person: Person | None = None  # set for a birthday tile
    finished: bool = False
    covered: int = 0  # gift recipients bought for or ticked Done
    total: int = 0  # gift recipients (holidays: not counting yourself)

    @property
    def key(self) -> str:
        pid = self.person.person_id if self.person else ""
        return f"{self.occasion.occasion_id}:{self.year}:{pid}"

    @property
    def title(self) -> str:
        if self.person is None:
            return self.occasion.name
        if self.person.is_self:
            return "My birthday"
        return f"{self.person.name}'s birthday"


def _covered(person: Person, occasion: Occasion, year: int, ideas: list[Idea]) -> bool:
    if is_done(person, occasion, year):
        return True
    return any(
        i.purchased
        and i.recipient_id == person.person_id
        and i.occasion_id == occasion.occasion_id
        and i.year == year
        for i in ideas
    )


def upcoming_occasions(
    occasions: list[Occasion],
    people: list[Person],
    today: date,
    *,
    ideas: list[Idea] | None = None,
    days: int = UPCOMING_DAYS,
) -> list[Upcoming]:
    """Everything happening in the next `days` days: soonest first, finished ones last.

    Holidays are one tile each. Birthdays get a tile per person (gift or card-only). A holiday
    is finished once everyone on it is ticked Done and every card is sent, or you mark it
    done; a birthday once that person is ticked Done and their card (if any) is sent.
    """
    ideas = ideas or []
    last = date.fromordinal(today.toordinal() + days)
    tiles: list[Upcoming] = []
    for occ in occasions:
        gift = recipients_for_occasion(people, occ)
        cards = card_only_for_occasion(people, occ)
        for year in (today.year, today.year + 1):
            if occ.date_source == "fixed":
                when = occasion_end_date(occasion=occ, person=Person("", ""), year=year)
                if not when or not today <= when <= last or not (gift or cards):
                    continue
                # Like the board's "covered" stat, your own wish list doesn't count.
                others = [p for p in gift if not p.is_self]
                covered = sum(_covered(p, occ, year, ideas) for p in others)
                done = is_closed(occ, year) or all_finished(gift, cards, occ, year)
                tiles.append(Upcoming(occ, year, when, None, done, covered, len(others)))
                continue
            for person in [*gift, *cards]:
                when = occasion_end_date(occasion=occ, person=person, year=year)
                if not when or not today <= when <= last:
                    continue
                if person in gift:
                    done = all_finished([person], [], occ, year)
                    covered, total = int(_covered(person, occ, year, ideas)), 1
                else:
                    done = all_finished([], [person], occ, year)
                    covered, total = 0, 0
                tiles.append(Upcoming(occ, year, when, person, done, covered, total))
    tiles.sort(key=lambda t: (t.finished, t.when, t.title.lower()))
    return tiles


def card_label(occasion: Occasion, year: int) -> str:
    """Card-sent tag, e.g. "Christmas 2026 card" (never collides with the gift Done tag)."""
    return f"{done_label(occasion, year)} card"


def gets_card(person: Person, occasion: Occasion) -> bool:
    return occasion.occasion_id in person.card_occasion_ids


def is_card_sent(person: Person, occasion: Occasion, year: int) -> bool:
    return card_label(occasion, year) in person.done_for


def set_card_sent(
    store: GiftStore, person: Person, occasion: Occasion, year: int, sent: bool
) -> None:
    _set_label(store, person, card_label(occasion, year), sent)


def board_ideas(ideas: list[Idea], *, occasion_id: str, year: int) -> dict[str, list[Idea]]:
    """Per recipient: open ideas first, then ideas bought for this occasion + year.

    An open idea pre-tagged for a specific occasion (or occasion + year) only shows on that
    board; untagged open ideas show everywhere.
    """
    grouped: dict[str, list[Idea]] = defaultdict(list)
    for idea in ideas:
        if not idea.recipient_id:
            continue
        if idea.occasion_id and idea.occasion_id != occasion_id:
            continue
        if idea.year is not None and idea.year != year:
            continue
        grouped[idea.recipient_id].append(idea)
    return _sort_grouped(grouped)


def ideas_by_person(ideas: list[Idea]) -> dict[str, list[Idea]]:
    """Every idea per recipient, whatever occasion or year it's for (the Ideas page)."""
    grouped: dict[str, list[Idea]] = defaultdict(list)
    for idea in ideas:
        if idea.recipient_id:
            grouped[idea.recipient_id].append(idea)
    return _sort_grouped(grouped)


def _sort_grouped(grouped: dict[str, list[Idea]]) -> dict[str, list[Idea]]:
    """Open first, then bought; newest added first within each (no timestamp: by title)."""
    for rows in grouped.values():
        rows.sort(key=lambda i: i.title.lower())
        rows.sort(key=lambda i: i.added_at, reverse=True)
        rows.sort(key=lambda i: i.purchased)
    return dict(grouped)


def set_purchased(idea: Idea, *, purchased: bool, occasion_id: str, year: int) -> Idea:
    if purchased:
        return replace(idea, purchased=True, occasion_id=occasion_id, year=year)
    return replace(idea, purchased=False, occasion_id=None, year=None)


def idea_to_archive(
    idea: Idea,
    *,
    recipient: Person | None,
    occasion: Occasion | None,
    given_on: date | None,
) -> ArchivedGift:
    return ArchivedGift(
        gift_id="",
        name=idea.title,
        recipient_id=idea.recipient_id,
        occasion_id=idea.occasion_id,
        year=idea.year,
        given_on=given_on,
        what=idea.title,
        purchased=idea.purchased,
        notes=idea.notes,
        link=idea.link,
        ask_from_person_ids=idea.ask_from_person_ids,
    )


@dataclass(frozen=True)
class CloseResult:
    archived: list[ArchivedGift]
    removed_idea_ids: list[str]


def plan_season_closes(
    *, ideas: list[Idea], people: list[Person], occasions: list[Occasion], today: date
) -> CloseResult:
    """Purchased ideas whose occasion date has passed → Archived gifts rows."""
    people_by_id = {p.person_id: p for p in people}
    occ_by_id = {o.occasion_id: o for o in occasions}
    archived: list[ArchivedGift] = []
    removed: list[str] = []
    for idea in ideas:
        if not idea.purchased or not idea.occasion_id or idea.year is None:
            continue
        occasion = occ_by_id.get(idea.occasion_id)
        recipient = people_by_id.get(idea.recipient_id)
        if occasion is None or recipient is None:
            continue
        end = occasion_end_date(occasion=occasion, person=recipient, year=idea.year)
        if season_is_open(end=end, today=today, year=idea.year):
            continue
        archived.append(
            idea_to_archive(idea, recipient=recipient, occasion=occasion, given_on=end or today)
        )
        removed.append(idea.idea_id)
    return CloseResult(archived=archived, removed_idea_ids=removed)


def run_season_closes(store: GiftStore, *, today: date) -> int:
    """Apply plan_season_closes to the store. Returns how many gifts were archived."""
    plan = plan_season_closes(
        ideas=store.list_ideas(),
        people=store.list_people(active_only=False),
        occasions=store.list_occasions(active_only=False),
        today=today,
    )
    if plan.archived:
        store.append_archived_gifts(plan.archived)
        store.delete_ideas(plan.removed_idea_ids)
    return len(plan.archived)


def archive_idea(
    store: GiftStore, idea: Idea, *, people: list[Person], occasions: list[Occasion]
) -> None:
    """Manually retire an idea (e.g. no longer relevant) into Archived gifts."""
    recipient = next((p for p in people if p.person_id == idea.recipient_id), None)
    occasion = next((o for o in occasions if o.occasion_id == idea.occasion_id), None)
    store.append_archived_gifts(
        [idea_to_archive(idea, recipient=recipient, occasion=occasion, given_on=None)]
    )
    store.delete_ideas([idea.idea_id])


def sort_archived(rows: list[ArchivedGift]) -> list[ArchivedGift]:
    """Most recently archived first. Rows with no archive time fall back to Given on / Year."""
    out = sorted(rows, key=lambda g: (g.given_on or date.min, g.year or 0), reverse=True)
    out.sort(key=lambda g: g.archived_at, reverse=True)
    return out


@dataclass(frozen=True)
class ArchivedGroup:
    """One person's archived gifts and ideas for one occasion and year."""

    label: str  # "Christmas 2025", or "No occasion"
    gifts: list[ArchivedGift]


def archived_by_occasion(
    gifts: list[ArchivedGift], person: Person, occasions: list[Occasion]
) -> list[ArchivedGroup]:
    """A person's archived rows grouped by occasion + year, most recent occasion first.

    Groups go by the occasion's date that year (their own birthday for birthdays), else the
    latest Given on. Rows with no occasion group by year; rows with neither come last.
    """
    by_id = {o.occasion_id: o for o in occasions}
    grouped: dict[tuple[str, int | None], list[ArchivedGift]] = defaultdict(list)
    for gift in sort_archived([g for g in gifts if g.recipient_id == person.person_id]):
        occ_id = gift.occasion_id if gift.occasion_id in by_id else None
        year = gift.year or (gift.given_on.year if gift.given_on else None)
        grouped[(occ_id or "", year)].append(gift)

    dated: list[tuple[date, bool, ArchivedGroup]] = []
    for (occ_id, year), rows in grouped.items():
        occasion = by_id.get(occ_id)
        when = None
        if occasion and year:
            when = occasion_end_date(occasion=occasion, person=person, year=year)
        when = when or max((g.given_on for g in rows if g.given_on), default=None)
        when = when or (date(year, 1, 1) if year else date.min)
        label = f"{occasion.name if occasion else ''} {year or ''}".strip() or "No occasion"
        dated.append((when, occasion is not None, ArchivedGroup(label, rows)))
    dated.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [group for _, _, group in dated]


def archive_to_idea(gift: ArchivedGift) -> Idea:
    return Idea(
        idea_id="",
        title=gift.what or gift.name,
        recipient_id=gift.recipient_id,
        purchased=gift.purchased,
        occasion_id=gift.occasion_id,
        year=gift.year,
        link=gift.link,
        notes=gift.notes,
        ask_from_person_ids=gift.ask_from_person_ids,
    )


def unarchive_gift(
    store: GiftStore,
    gift: ArchivedGift,
    *,
    people: list[Person],
    occasions: list[Occasion],
    today: date,
) -> Idea:
    """Move an archived gift back to Ideas.

    A bought gift whose occasion has already passed would just be archived again by the
    season close, so it comes back as an open idea (not bought, no occasion) instead.
    """
    idea = archive_to_idea(gift)
    plan = plan_season_closes(
        ideas=[replace(idea, idea_id="pending")], people=people, occasions=occasions, today=today
    )
    if plan.archived:
        idea = replace(idea, purchased=False, occasion_id=None, year=None)
    stored = store.upsert_idea(idea)
    store.delete_archived_gifts([gift.gift_id])
    return stored
