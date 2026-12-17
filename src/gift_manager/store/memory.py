"""In-memory store: used by tests and by demo mode (GIFT_MANAGER_DEMO=1)."""

from __future__ import annotations

import uuid
from dataclasses import replace
from datetime import UTC, date, datetime

from gift_manager.models import ArchivedGift, Idea, Occasion, Person
from gift_manager.store.base import GiftStore, filter_ideas


class MemoryGiftStore(GiftStore):
    def __init__(
        self,
        *,
        occasions: list[Occasion] | None = None,
        people: list[Person] | None = None,
        ideas: list[Idea] | None = None,
        archived: list[ArchivedGift] | None = None,
    ) -> None:
        self.occasions = list(occasions or [])
        self.people = list(people or [])
        self.ideas = {i.idea_id: i for i in ideas or []}
        self.archived = list(archived or [])

    def list_occasions(self, *, active_only: bool = True) -> list[Occasion]:
        return [o for o in self.occasions if o.active or not active_only]

    def list_people(self, *, active_only: bool = True) -> list[Person]:
        return [p for p in self.people if p.active or not active_only]

    def list_ideas(self, *, occasion_id: str | None = None, year: int | None = None) -> list[Idea]:
        return filter_ideas(list(self.ideas.values()), occasion_id=occasion_id, year=year)

    def list_archived_gifts(self, *, recipient_id: str | None = None) -> list[ArchivedGift]:
        return [g for g in self.archived if not recipient_id or g.recipient_id == recipient_id]

    def upsert_idea(self, idea: Idea) -> Idea:
        if not idea.idea_id:
            idea = replace(
                idea,
                idea_id=uuid.uuid4().hex[:12],
                added_at=idea.added_at or datetime.now(UTC).isoformat(),
            )
        self.ideas[idea.idea_id] = idea
        return idea

    def upsert_person(self, person: Person) -> Person:
        if not person.person_id:
            person = replace(person, person_id=uuid.uuid4().hex[:12])
            self.people.append(person)
            return person
        self.people = [person if p.person_id == person.person_id else p for p in self.people]
        return person

    def append_archived_gifts(self, rows: list[ArchivedGift]) -> None:
        now = datetime.now(UTC).isoformat()
        for row in rows:
            self.archived.append(
                replace(
                    row,
                    gift_id=row.gift_id or uuid.uuid4().hex,
                    archived_at=row.archived_at or now,
                )
            )

    def upsert_occasion(self, occasion: Occasion) -> Occasion:
        if not occasion.occasion_id:
            occasion = replace(occasion, occasion_id=uuid.uuid4().hex[:12])
            self.occasions.append(occasion)
            return occasion
        self.occasions = [
            occasion if o.occasion_id == occasion.occasion_id else o for o in self.occasions
        ]
        return occasion

    def update_archived_gift(self, gift: ArchivedGift) -> ArchivedGift:
        self.archived = [gift if g.gift_id == gift.gift_id else g for g in self.archived]
        return gift

    def delete_archived_gifts(self, gift_ids: list[str]) -> None:
        drop = set(gift_ids)
        self.archived = [g for g in self.archived if g.gift_id not in drop]

    def save_ideas(self, ideas: list[Idea]) -> None:
        for idea in ideas:
            self.upsert_idea(idea)

    def set_done_for(self, person_id: str, labels: tuple[str, ...]) -> None:
        self.people = [
            replace(p, done_for=tuple(labels)) if p.person_id == person_id else p
            for p in self.people
        ]

    def set_closed_for(self, occasion_id: str, years: tuple[str, ...]) -> None:
        self.occasions = [
            replace(o, closed_for=tuple(years)) if o.occasion_id == occasion_id else o
            for o in self.occasions
        ]

    def delete_ideas(self, idea_ids: list[str]) -> None:
        for idea_id in idea_ids:
            self.ideas.pop(idea_id, None)


def demo_store(today: date) -> MemoryGiftStore:
    """Sample household data relative to `today`, so seasons are open on first run."""
    y = today.year
    occasions = [
        Occasion("occ-bday", "Birthday", "person_birthday"),
        Occasion("occ-xmas", "Christmas", "fixed", month=12, day=25),
        Occasion("occ-val", "Valentine's Day", "fixed", month=2, day=14),
    ]
    people = [
        Person("p-self", "Me", date(1990, 3, 3), ("occ-xmas", "occ-bday"), 0, is_self=True),
        Person("p-sam", "Sam", date(1989, 7, 12), ("occ-xmas", "occ-bday", "occ-val"), 1),
        Person(
            "p-mom",
            "Mom",
            date(1960, 12, 30),
            ("occ-xmas", "occ-bday"),
            2,
            card_occasion_ids=("occ-xmas", "occ-bday"),
        ),
        Person(
            "p-dad",
            "Dad",
            date(1958, 4, 18),
            ("occ-xmas", "occ-bday"),
            3,
            done_for=(f"Christmas {y}",),
        ),
        Person(
            "p-smiths",
            "The Smiths",
            None,
            ("occ-xmas",),
            4,
            is_group=True,
            member_ids=("p-mom", "p-dad"),
        ),
    ]
    people += [
        Person(
            "p-linda",
            "Aunt Linda",
            None,
            (),
            10,
            card_occasion_ids=("occ-xmas",),
            done_for=(f"Christmas {y} card",),
        ),
        Person(
            "p-rick",
            "Uncle Rick",
            date(1962, 12, 28),
            (),
            11,
            card_occasion_ids=("occ-xmas", "occ-bday"),
        ),
        Person("p-patel", "Mrs. Patel", None, (), 12, card_occasion_ids=("occ-xmas",)),
        Person(
            "p-millers",
            "The Millers",
            None,
            (),
            14,
            card_occasion_ids=("occ-xmas",),
            is_group=True,
            member_ids=("p-mill-tom", "p-mill-ann"),
        ),
        Person("p-mill-tom", "Tom", None, (), 20, active=False),
        Person("p-mill-ann", "Ann", None, (), 21, active=False),
        Person(
            "p-emma",
            "Cousin Emma",
            date(1995, 12, 12),
            ("occ-xmas",),
            13,
            card_occasion_ids=("occ-bday",),
        ),
    ]
    ideas = [
        Idea(
            "i1", "Carbon steel pan", "p-sam", True, "occ-xmas", y, notes="From the kitchen store"
        ),
        Idea("i2", "Salt Fat Acid Heat (cookbook)", "p-sam", link="https://example.com/book"),
        Idea("i3", "Concert tickets", "p-sam", ask_from_person_ids=("p-mom",)),
        Idea("i4", "Heated throw blanket", "p-mom", True, "occ-xmas", y),
        Idea("i5", "Photo book of the grandkids", "p-mom"),
        Idea("i6", "Pickleball paddle set", "p-dad", notes="Ask Mom about grip size"),
        Idea(
            "i7",
            "Cozy wool socks",
            "p-self",
            notes="Size M, any neutral color",
            link="https://example.com/socks",
            price=24,
            ask_from_person_ids=("p-mom",),
        ),
        Idea(
            "i9",
            "Dutch oven, 5.5 qt",
            "p-self",
            notes="Any color but red",
            link="https://example.com/dutch-oven",
            price=420,
            ask_from_person_ids=("p-mom", "p-smiths"),
        ),
        Idea("i10", "Pottery class gift card", "p-self", ask_from_person_ids=("p-dad",)),
        Idea("i8", "Board game night bundle", "p-smiths"),
    ]
    archived = [
        ArchivedGift(
            "g1",
            f"{y - 1} · Sam · Christmas",
            "p-sam",
            "occ-xmas",
            y - 1,
            date(y - 1, 12, 25),
            "Espresso grinder",
            True,
            archived_at=f"{y}-01-02T09:00:00Z",
        ),
        ArchivedGift(
            "g2",
            f"{y - 1} · Mom · Christmas",
            "p-mom",
            "occ-xmas",
            y - 1,
            date(y - 1, 12, 25),
            "Gardening gloves",
            True,
            archived_at=f"{y}-01-02T09:00:00Z",
        ),
        ArchivedGift(
            "g3",
            f"{y} · Dad · Birthday",
            "p-dad",
            "occ-bday",
            y,
            date(y, 4, 18),
            "Fishing hat",
            True,
            archived_at=f"{y}-04-20T09:00:00Z",
        ),
        ArchivedGift(
            "g4",
            "Bread maker",
            "p-sam",
            what="Bread maker",
            notes="Already has one",
            archived_at=f"{y}-{today.month:02d}-01T09:00:00Z",
        ),
    ]
    return MemoryGiftStore(occasions=occasions, people=people, ideas=ideas, archived=archived)
