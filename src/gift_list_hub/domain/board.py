from __future__ import annotations

from collections import defaultdict
from datetime import date

from gift_list_hub.domain.season import close_season_items, occasion_end_date, season_is_open
from gift_list_hub.models import CurrentItem, Occasion, Person, PersonOccasion
from gift_list_hub.store.base import GiftStore


def people_for_occasion(
    mappings: list[PersonOccasion],
    people: list[Person],
    occasion_id: str,
) -> list[Person]:
    ids = {m.person_id for m in mappings if m.occasion_id == occasion_id}
    return [p for p in people if p.person_id in ids]


def group_items_by_person(items: list[CurrentItem]) -> dict[str, list[CurrentItem]]:
    grouped: dict[str, list[CurrentItem]] = defaultdict(list)
    for item in items:
        grouped[item.person_id].append(item)
    for pid in grouped:
        grouped[pid].sort(key=lambda i: (not i.purchased, i.title.lower()))
    return dict(grouped)


def run_season_closes(
    store: GiftStore,
    *,
    today: date,
    people: list[Person],
    occasions: list[Occasion],
    mappings: list[PersonOccasion],
) -> int:
    """Close every person×occasion×year bucket whose end date is in the past."""
    occasion_by_id = {o.occasion_id: o for o in occasions}
    all_items = store.list_current_items(include_archived=False)
    by_key: dict[tuple[str, str, int], list[CurrentItem]] = defaultdict(list)
    for item in all_items:
        by_key[(item.person_id, item.occasion_id, item.year)].append(item)

    people_by_id = {p.person_id: p for p in people}
    closed = 0
    items_by_id = {i.item_id: i for i in store.list_current_items(include_archived=True)}

    for (person_id, occasion_id, year), bucket in by_key.items():
        person = people_by_id.get(person_id)
        occasion = occasion_by_id.get(occasion_id)
        if not person or not occasion:
            continue
        end = occasion_end_date(occasion=occasion, person=person, year=year)
        if season_is_open(end=end, today=today):
            continue
        new_gifts, new_bucket = close_season_items(
            items=bucket,
            person=person,
            occasion=occasion,
            year=year,
            today=today,
        )
        if not new_gifts and all(i.archived for i in new_bucket):
            continue
        store.append_gifts_given(new_gifts)
        for item in new_bucket:
            items_by_id[item.item_id] = item
        closed += 1

    store.save_current_items(list(items_by_id.values()))
    return closed