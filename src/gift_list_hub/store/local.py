from __future__ import annotations

import json
import uuid
from datetime import date
from pathlib import Path

from gift_list_hub.models import CurrentItem, GiftGiven, Occasion, Person, PersonOccasion
from gift_list_hub.store.base import GiftStore


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value[:10])


class LocalGiftStore(GiftStore):
    def __init__(self, path: Path) -> None:
        self._path = path

    def _load(self) -> dict:
        if not self._path.exists():
            return {
                "occasions": [],
                "people": [],
                "person_occasions": [],
                "current_items": [],
                "gifts_given": [],
            }
        return json.loads(self._path.read_text(encoding="utf-8"))

    def _save(self, data: dict) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def list_occasions(self, *, active_only: bool = True) -> list[Occasion]:
        rows = self._load().get("occasions", [])
        out = [
            Occasion(
                occasion_id=str(r["occasion_id"]),
                name=str(r["name"]),
                date_source=r["date_source"],
                month=r.get("month"),
                day=r.get("day"),
                active=bool(r.get("active", True)),
            )
            for r in rows
        ]
        return [o for o in out if o.active] if active_only else out

    def list_people(self, *, active_only: bool = True) -> list[Person]:
        rows = self._load().get("people", [])
        out = [
            Person(
                person_id=str(r["person_id"]),
                name=str(r["name"]),
                birthday=_parse_date(r.get("birthday")),
                preferences=str(r.get("preferences", "")),
                active=bool(r.get("active", True)),
                is_self=bool(r.get("is_self", False)),
            )
            for r in rows
        ]
        return [p for p in out if p.active] if active_only else out

    def list_person_occasions(self) -> list[PersonOccasion]:
        return [
            PersonOccasion(
                mapping_id=str(r["mapping_id"]),
                person_id=str(r["person_id"]),
                occasion_id=str(r["occasion_id"]),
            )
            for r in self._load().get("person_occasions", [])
        ]

    def list_current_items(
        self,
        *,
        occasion_id: str | None = None,
        year: int | None = None,
        include_archived: bool = False,
    ) -> list[CurrentItem]:
        out: list[CurrentItem] = []
        for r in self._load().get("current_items", []):
            item = CurrentItem(
                item_id=str(r["item_id"]),
                title=str(r["title"]),
                person_id=str(r["person_id"]),
                occasion_id=str(r["occasion_id"]),
                year=int(r["year"]),
                purchased=bool(r.get("purchased", False)),
                link=str(r.get("link", "")),
                notes=str(r.get("notes", "")),
                archived=bool(r.get("archived", False)),
            )
            if not include_archived and item.archived:
                continue
            if occasion_id and item.occasion_id != occasion_id:
                continue
            if year is not None and item.year != year:
                continue
            out.append(item)
        return out

    def list_gifts_given(self, *, person_id: str | None = None) -> list[GiftGiven]:
        out: list[GiftGiven] = []
        for r in self._load().get("gifts_given", []):
            row = GiftGiven(
                gift_id=str(r.get("gift_id", "")),
                name=str(r.get("name", "")),
                person_id=str(r["person_id"]),
                occasion_id=str(r["occasion_id"]),
                year=int(r["year"]),
                given_on=_parse_date(r.get("given_on")),
                what=str(r.get("what", "")),
                notes=str(r.get("notes", "")),
            )
            if person_id and row.person_id != person_id:
                continue
            out.append(row)
        return out

    def upsert_current_item(self, item: CurrentItem) -> CurrentItem:
        data = self._load()
        raw = data.get("current_items", [])
        record = {
            "item_id": item.item_id or uuid.uuid4().hex[:12],
            "title": item.title,
            "person_id": item.person_id,
            "occasion_id": item.occasion_id,
            "year": item.year,
            "purchased": item.purchased,
            "link": item.link,
            "notes": item.notes,
            "archived": item.archived,
        }
        replaced = False
        for i, row in enumerate(raw):
            if row["item_id"] == item.item_id and item.item_id:
                raw[i] = record
                replaced = True
                break
        if not replaced:
            raw.append(record)
        data["current_items"] = raw
        self._save(data)
        return CurrentItem(**{**item.__dict__, "item_id": record["item_id"]})

    def append_gifts_given(self, rows: list[GiftGiven]) -> None:
        if not rows:
            return
        data = self._load()
        raw = data.get("gifts_given", [])
        for row in rows:
            raw.append(
                {
                    "gift_id": row.gift_id or uuid.uuid4().hex[:12],
                    "name": row.name,
                    "person_id": row.person_id,
                    "occasion_id": row.occasion_id,
                    "year": row.year,
                    "given_on": row.given_on.isoformat() if row.given_on else None,
                    "what": row.what,
                    "notes": row.notes,
                }
            )
        data["gifts_given"] = raw
        self._save(data)

    def save_current_items(self, items: list[CurrentItem]) -> None:
        data = self._load()
        data["current_items"] = [
            {
                "item_id": i.item_id,
                "title": i.title,
                "person_id": i.person_id,
                "occasion_id": i.occasion_id,
                "year": i.year,
                "purchased": i.purchased,
                "link": i.link,
                "notes": i.notes,
                "archived": i.archived,
            }
            for i in items
        ]
        self._save(data)