from __future__ import annotations

from gift_manager.config import Settings
from gift_manager.integrations.notion import client as nc
from gift_manager.integrations.notion.mappers import (
    archived_gift_to_properties,
    idea_to_properties,
    occasion_to_properties,
    page_to_archived_gift,
    page_to_idea,
    page_to_occasion,
    page_to_person,
    person_to_properties,
)
from gift_manager.models import ArchivedGift, Idea, Occasion, Person
from gift_manager.store.base import GiftStore, filter_ideas


class NotionGiftStore(GiftStore):
    """Reads and writes the four v2 databases under the Gift Manager hub page."""

    def __init__(self, settings: Settings) -> None:
        settings.require_notion()
        self._s = settings
        self._client = nc.make_client(settings.notion_api_key)
        self._columns: dict[str, set[str] | None] = {}

    def _existing(self, data_source_id: str, props: dict) -> dict:
        """Drop properties the database doesn't have yet (Notion rejects unknown columns).

        Lets the app write new detail columns as soon as they're added in Notion, without
        breaking against an older schema.
        """
        if data_source_id not in self._columns:
            try:
                ds = self._client.request(path=f"data_sources/{data_source_id}", method="GET")
                self._columns[data_source_id] = set((ds.get("properties") or {}).keys())
            except Exception:  # noqa: BLE001 - fall back to sending everything
                self._columns[data_source_id] = None
        cols = self._columns[data_source_id]
        return props if cols is None else {k: v for k, v in props.items() if k in cols}

    def _pages(self, data_source_id: str) -> list[dict]:
        return nc.paginate_data_source(self._client, data_source_id)

    def _parent(self, data_source_id: str) -> dict:
        return {"type": "data_source_id", "data_source_id": data_source_id}

    def list_occasions(self, *, active_only: bool = True) -> list[Occasion]:
        rows = [page_to_occasion(p) for p in self._pages(self._s.notion_occasions_ds_id)]
        rows = [o for o in rows if o.name]
        return [o for o in rows if o.active] if active_only else rows

    def list_people(self, *, active_only: bool = True) -> list[Person]:
        rows = [page_to_person(p) for p in self._pages(self._s.notion_people_ds_id)]
        rows = [p for p in rows if p.name]
        return [p for p in rows if p.active] if active_only else rows

    def list_ideas(self, *, occasion_id: str | None = None, year: int | None = None) -> list[Idea]:
        rows = [page_to_idea(p) for p in self._pages(self._s.notion_ideas_ds_id)]
        rows = [i for i in rows if i.title]
        return filter_ideas(rows, occasion_id=occasion_id, year=year)

    def list_archived_gifts(self, *, recipient_id: str | None = None) -> list[ArchivedGift]:
        pages = self._pages(self._s.notion_archived_gifts_ds_id)
        rows = [page_to_archived_gift(p) for p in pages]
        if recipient_id:
            rows = [g for g in rows if g.recipient_id == recipient_id]
        return rows

    def upsert_idea(self, idea: Idea) -> Idea:
        props = self._existing(self._s.notion_ideas_ds_id, idea_to_properties(idea))
        if idea.idea_id:
            page = self._client.pages.update(page_id=idea.idea_id, properties=props)
        else:
            page = self._client.pages.create(
                parent=self._parent(self._s.notion_ideas_ds_id), properties=props
            )
        return page_to_idea(page)

    def upsert_person(self, person: Person) -> Person:
        ds = self._s.notion_people_ds_id
        props = self._existing(ds, person_to_properties(person))
        if "Gift occasions" in props and "Occasions" in props:
            # Schema lookup failed: send only the current column name.
            props.pop("Occasions")
        if person.person_id:
            page = self._client.pages.update(page_id=person.person_id, properties=props)
        else:
            page = self._client.pages.create(parent=self._parent(ds), properties=props)
        return page_to_person(page)

    def upsert_occasion(self, occasion: Occasion) -> Occasion:
        ds = self._s.notion_occasions_ds_id
        props = self._existing(ds, occasion_to_properties(occasion))
        if occasion.occasion_id:
            page = self._client.pages.update(page_id=occasion.occasion_id, properties=props)
        else:
            page = self._client.pages.create(parent=self._parent(ds), properties=props)
        return page_to_occasion(page)

    def update_archived_gift(self, gift: ArchivedGift) -> ArchivedGift:
        ds = self._s.notion_archived_gifts_ds_id
        page = self._client.pages.update(
            page_id=gift.gift_id,
            properties=self._existing(ds, archived_gift_to_properties(gift)),
        )
        return page_to_archived_gift(page)

    def append_archived_gifts(self, rows: list[ArchivedGift]) -> None:
        for row in rows:
            self._client.pages.create(
                parent=self._parent(self._s.notion_archived_gifts_ds_id),
                properties=self._existing(
                    self._s.notion_archived_gifts_ds_id, archived_gift_to_properties(row)
                ),
            )

    def delete_archived_gifts(self, gift_ids: list[str]) -> None:
        for gift_id in gift_ids:
            self._client.pages.update(page_id=gift_id, in_trash=True)

    def save_ideas(self, ideas: list[Idea]) -> None:
        for idea in ideas:
            self.upsert_idea(idea)

    def set_done_for(self, person_id: str, labels: tuple[str, ...]) -> None:
        self._client.pages.update(
            page_id=person_id, properties={"Done for": nc.multi_select_prop(list(labels))}
        )

    def set_closed_for(self, occasion_id: str, years: tuple[str, ...]) -> None:
        self._client.pages.update(
            page_id=occasion_id, properties={"Closed for": nc.multi_select_prop(list(years))}
        )

    def delete_ideas(self, idea_ids: list[str]) -> None:
        for idea_id in idea_ids:
            self._client.pages.update(page_id=idea_id, in_trash=True)
