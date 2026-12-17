"""Contract tests for NotionGiftStore against fake Notion pages (no network)."""

from __future__ import annotations

from datetime import date
from unittest.mock import MagicMock

import pytest

from gift_manager.config import Settings
from gift_manager.integrations.notion import client as nc
from gift_manager.models import ArchivedGift, Idea, Occasion, Person
from gift_manager.store.notion import NotionGiftStore


def _rel(*ids: str) -> dict:
    return {"type": "relation", "relation": [{"id": i} for i in ids]}


def _title(text: str) -> dict:
    return {"type": "title", "title": [{"plain_text": text}] if text else []}


def _text(text: str) -> dict:
    return {"type": "rich_text", "rich_text": [{"plain_text": text}] if text else []}


def _check(v: bool) -> dict:
    return {"type": "checkbox", "checkbox": v}


def _num(v) -> dict:
    return {"type": "number", "number": v}


def _date(v: str | None) -> dict:
    return {"type": "date", "date": {"start": v} if v else None}


def _select(v: str | None) -> dict:
    return {"type": "select", "select": {"name": v} if v else None}


PAGES = {
    "occ": [
        {
            "id": "o1",
            "properties": {
                "Occasion": _title("Christmas"),
                "Date source": _select("fixed"),
                "Month": _num(12),
                "Day": _num(25),
                "Active": _check(True),
            },
        },
        {
            "id": "o2",
            "properties": {
                "Occasion": _title("Old"),
                "Active": _check(False),
                "Date source": _select(None),
            },
        },
    ],
    "ppl": [
        {
            "id": "p1",
            "properties": {
                "Name": _title("Sam"),
                "Active": _check(True),
                "Is self": _check(False),
                "Birthday": _date("1990-07-12"),
                "Occasions": _rel("o1"),
                "Sort order": _num(2),
                "Is group": _check(False),
                "Members": _rel(),
                "Askable for wish list": _check(True),
            },
        },
        {
            "id": "p2",
            "properties": {
                "Name": _title("Smiths"),
                "Active": _check(True),
                "Is group": _check(True),
                "Members": _rel("p1"),
                "Occasions": _rel("o1"),
                "Sort order": _num(None),
                "Birthday": _date(None),
            },
        },
        {"id": "p3", "properties": {"Name": _title(""), "Active": _check(True)}},
    ],
    "ideas": [
        {
            "id": "i1",
            "created_time": "2026-10-01T12:00:00.000Z",
            "properties": {
                "Gift idea": _title("Pan"),
                "Gifts for": _rel("p1"),
                "Purchased": _check(True),
                "Occasion": _rel("o1"),
                "Year": _num(2026),
                "Link": {"type": "url", "url": "https://x.test"},
                "Price": _num(24.5),
                "Notes": _text("n"),
                "Ask from": _rel("p2"),
            },
        },
        {
            "id": "i2",
            "properties": {
                "Gift idea": _title("Book"),
                "Gifts for": _rel("p1"),
                "Purchased": _check(False),
                "Occasion": _rel(),
                "Year": _num(None),
                "Link": {"type": "url", "url": None},
            },
        },
    ],
    "arch": [
        {
            "id": "a1",
            "created_time": "2026-01-02T09:00:00.000Z",
            "properties": {
                "Name": _title("2025 · Sam · Christmas"),
                "Gifts for": _rel("p1"),
                "Occasion": _rel("o1"),
                "Year": _num(2025),
                "What": _text("Grinder"),
                "Given on": _date("2025-12-25"),
                "Purchased": _check(True),
                "Notes": _text(""),
            },
        },
    ],
}


DETAIL_COLS = ["Link", "Price", "Ask from", "Notes", "Gifts for", "Occasion", "Year", "Purchased"]
COLUMNS = {
    "idea-ds": ["Gift idea", *DETAIL_COLS],
    "arch-ds": ["Name", "Given on", "What", "From", *DETAIL_COLS],
}


def _schema(columns: dict[str, list[str]]):
    def request(*, path: str, method: str, **_kw) -> dict:
        ds = path.split("/")[1]
        return {"properties": {c: {} for c in columns.get(ds, [])}}

    return request


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch):
    client = MagicMock()
    client.request.side_effect = _schema(COLUMNS)
    by_ds = {"occ-ds": "occ", "ppl-ds": "ppl", "idea-ds": "ideas", "arch-ds": "arch"}
    monkeypatch.setattr(nc, "make_client", lambda _key: client)
    monkeypatch.setattr(nc, "paginate_data_source", lambda _c, ds: PAGES[by_ds[ds]])
    settings = Settings(
        _env_file=None,
        NOTION_API_KEY="secret_test",
        NOTION_OCCASIONS_DS_ID="collection://occ-ds",
        NOTION_PEOPLE_DS_ID="ppl-ds",
        NOTION_IDEAS_DS_ID="idea-ds",
        NOTION_ARCHIVED_GIFTS_DS_ID="arch-ds",
    )
    return NotionGiftStore(settings), client


def test_requires_api_key() -> None:
    with pytest.raises(RuntimeError, match="NOTION_API_KEY"):
        NotionGiftStore(Settings(_env_file=None, NOTION_API_KEY=""))


def test_old_env_names_still_accepted() -> None:
    s = Settings(_env_file=None, OCCASIONS_DS_ID="collection://abc")
    assert s.notion_occasions_ds_id == "abc"
    assert s.notion_ideas_ds_id  # falls back to the v2 default


def test_reads_occasions_and_people(fake) -> None:
    store, _ = fake
    assert [o.name for o in store.list_occasions()] == ["Christmas"]
    assert len(store.list_occasions(active_only=False)) == 2
    people = store.list_people()
    assert [p.name for p in people] == ["Sam", "Smiths"]
    sam, smiths = people
    assert sam.birthday == date(1990, 7, 12) and sam.occasion_ids == ("o1",)
    assert sam.sort_order == 2
    assert smiths.is_group and smiths.member_ids == ("p1",) and smiths.sort_order is None


def test_reads_ideas_and_filters(fake) -> None:
    store, _ = fake
    pan, book = store.list_ideas()
    assert (pan.recipient_id, pan.occasion_id, pan.year, pan.link) == (
        "p1",
        "o1",
        2026,
        "https://x.test",
    )
    assert pan.ask_from_person_ids == ("p2",) and pan.added_year == 2026
    assert pan.price == 24.5 and pan.added_at.startswith("2026")
    assert book.occasion_id is None and book.year is None and book.link == ""
    assert book.price is None
    assert [i.title for i in store.list_ideas(occasion_id="o1", year=2026)] == ["Pan"]


def test_reads_archived(fake) -> None:
    store, _ = fake
    (gift,) = store.list_archived_gifts(recipient_id="p1")
    assert gift.what == "Grinder" and gift.given_on == date(2025, 12, 25) and gift.purchased
    assert gift.archived_at.startswith("2026-01-02")
    assert store.list_archived_gifts(recipient_id="nobody") == []


def test_create_idea_sends_v2_properties(fake) -> None:
    store, client = fake
    client.pages.create.return_value = PAGES["ideas"][1]
    store.upsert_idea(Idea("", "Book", "p1", ask_from_person_ids=("p2",)))
    kwargs = client.pages.create.call_args.kwargs
    assert kwargs["parent"] == {"type": "data_source_id", "data_source_id": "idea-ds"}
    props = kwargs["properties"]
    assert props["Gift idea"]["title"][0]["text"]["content"] == "Book"
    assert props["Gifts for"] == {"relation": [{"id": "p1"}]}
    assert props["Occasion"] == {"relation": []}
    assert props["Year"] == {"number": None}
    assert props["Link"] == {"url": None}
    assert props["Price"] == {"number": None}
    assert props["Ask from"] == {"relation": [{"id": "p2"}]}


def test_update_idea_marks_purchased(fake) -> None:
    store, client = fake
    client.pages.update.return_value = PAGES["ideas"][0]
    store.upsert_idea(Idea("i1", "Pan", "p1", True, "o1", 2026))
    kwargs = client.pages.update.call_args.kwargs
    assert kwargs["page_id"] == "i1"
    assert kwargs["properties"]["Purchased"] == {"checkbox": True}
    assert kwargs["properties"]["Year"] == {"number": 2026.0}


def test_archive_and_delete(fake) -> None:
    store, client = fake
    gift = ArchivedGift(
        "", "2026 · Sam · Christmas", "p1", "o1", 2026, date(2026, 12, 25), "Pan", True
    )
    store.append_archived_gifts([gift])
    props = client.pages.create.call_args.kwargs["properties"]
    assert props["Given on"] == {"date": {"start": "2026-12-25"}}
    assert props["What"]["rich_text"][0]["text"]["content"] == "Pan"
    store.delete_ideas(["i1"])
    client.pages.update.assert_called_with(page_id="i1", in_trash=True)
    store.delete_archived_gifts(["a1"])
    client.pages.update.assert_called_with(page_id="a1", in_trash=True)


def test_columns_missing_in_notion_are_not_sent(monkeypatch: pytest.MonkeyPatch, fake) -> None:
    _store, client = fake
    client.request.side_effect = _schema({"idea-ds": ["Gift idea", "Gifts for", "Purchased"]})
    store = NotionGiftStore(_store._s)
    client.pages.create.return_value = PAGES["ideas"][1]
    store.upsert_idea(Idea("", "Boots", "p1", link="https://x.test", notes="n"))
    assert set(client.pages.create.call_args.kwargs["properties"]) == {
        "Gift idea",
        "Gifts for",
        "Purchased",
    }


def test_archived_name_is_used_when_what_is_empty(monkeypatch: pytest.MonkeyPatch, fake) -> None:
    store, _ = fake
    page = {
        "id": "a2",
        "properties": {
            "Name": _title("Robe"),
            "Gifts for": _rel("p1"),
            "What": _text(""),
            "From": _rel("p2"),
        },
    }
    monkeypatch.setattr(nc, "paginate_data_source", lambda _c, ds: [page])
    (gift,) = store.list_archived_gifts()
    assert gift.what == "Robe" and gift.from_person_ids == ("p2",)


def test_done_for_reads_and_writes(monkeypatch: pytest.MonkeyPatch, fake) -> None:
    store, client = fake
    page = {
        "id": "p9",
        "properties": {
            "Name": _title("Dad"),
            "Active": _check(True),
            "Done for": {"type": "multi_select", "multi_select": [{"name": "Christmas 2026"}]},
        },
    }
    monkeypatch.setattr(nc, "paginate_data_source", lambda _c, ds: [page])
    assert store.list_people()[0].done_for == ("Christmas 2026",)
    store.set_done_for("p9", ("Christmas 2026", "Birthday 2026"))
    client.pages.update.assert_called_with(
        page_id="p9",
        properties={
            "Done for": {"multi_select": [{"name": "Christmas 2026"}, {"name": "Birthday 2026"}]}
        },
    )


def test_gift_and_card_occasions_columns(monkeypatch: pytest.MonkeyPatch, fake) -> None:
    store, _ = fake
    old = {"id": "p1", "properties": {"Name": _title("Old"), "Occasions": _rel("o1")}}
    new = {
        "id": "p2",
        "properties": {
            "Name": _title("New"),
            "Gift occasions": _rel("o1"),
            "Card occasions": _rel("o2"),
        },
    }
    monkeypatch.setattr(nc, "paginate_data_source", lambda _c, ds: [old, new])
    a, b = store.list_people()
    assert a.occasion_ids == ("o1",) and a.card_occasion_ids == ()
    assert b.occasion_ids == ("o1",) and b.card_occasion_ids == ("o2",)


def test_upsert_person_writes_editable_columns(monkeypatch: pytest.MonkeyPatch, fake) -> None:
    store, client = fake
    cols = ["Name", "Birthday", "Gift occasions", "Card occasions", "Sort order", "Active"]
    cols += ["Is self", "Askable for wish list", "Is group", "Members", "Done for", "Groups"]
    client.request.side_effect = _schema({"ppl-ds": cols})
    client.pages.update.return_value = {"id": "p1", "properties": {"Name": _title("Sammy")}}
    person = Person(
        "p1",
        "Sammy",
        date(1990, 7, 12),
        ("o1",),
        sort_order=3,
        card_occasion_ids=("o2",),
        member_ids=("p2",),  # dropped: not a group
        done_for=("Christmas 2026",),  # board-managed, never sent
    )
    assert store.upsert_person(person).name == "Sammy"
    props = client.pages.update.call_args.kwargs["properties"]
    assert set(props) == set(cols) - {"Done for", "Groups"}
    assert props["Birthday"] == {"date": {"start": "1990-07-12"}}
    assert props["Gift occasions"] == {"relation": [{"id": "o1"}]}
    assert props["Card occasions"] == {"relation": [{"id": "o2"}]}
    assert props["Sort order"] == {"number": 3.0}
    assert props["Members"] == {"relation": []}


def test_upsert_person_old_occasions_column_and_create(
    monkeypatch: pytest.MonkeyPatch, fake
) -> None:
    store, client = fake
    client.request.side_effect = _schema({"ppl-ds": ["Name", "Occasions", "Birthday"]})
    client.pages.create.return_value = {"id": "new", "properties": {"Name": _title("Kim")}}
    assert store.upsert_person(Person("", "Kim", None, ("o1",))).person_id == "new"
    kwargs = client.pages.create.call_args.kwargs
    assert kwargs["parent"] == {"type": "data_source_id", "data_source_id": "ppl-ds"}
    assert kwargs["properties"] == {
        "Name": {"title": [{"type": "text", "text": {"content": "Kim"}}]},
        "Occasions": {"relation": [{"id": "o1"}]},
        "Birthday": {"date": None},
    }


def test_upsert_person_without_schema_sends_gift_occasions_only(fake) -> None:
    store, client = fake
    client.request.side_effect = RuntimeError("no schema access")
    client.pages.update.return_value = {"id": "p1", "properties": {}}
    store.upsert_person(Person("p1", "Sam"))
    props = client.pages.update.call_args.kwargs["properties"]
    assert "Gift occasions" in props and "Occasions" not in props


def test_notion_upsert_occasion_writes_every_column(fake) -> None:
    store, client = fake
    cols = ["Occasion", "Date source", "Month", "Day", "Active", "Notes", "Gift recipients"]
    client.request.side_effect = _schema({"occ-ds": cols})
    client.pages.create.return_value = {"id": "new", "properties": {}}
    store.upsert_occasion(Occasion("", "Anniversary", "fixed", month=6, day=14, notes="Ours"))
    props = client.pages.create.call_args.kwargs["properties"]
    assert set(props) == set(cols) - {"Gift recipients"}
    assert props["Date source"] == {"select": {"name": "fixed"}}
    assert props["Month"] == {"number": 6.0}
    assert props["Day"] == {"number": 14.0}

    client.pages.update.return_value = {"id": "o2", "properties": {}}
    store.upsert_occasion(Occasion("o2", "Birthday", "person_birthday", month=1, day=1))
    props = client.pages.update.call_args.kwargs["properties"]
    assert props["Month"] == {"number": None}, "birthday occasions keep no fixed date"


def test_notion_update_archived_gift(fake) -> None:
    store, client = fake
    client.pages.update.return_value = {"id": "g1", "properties": {}}
    gift = ArchivedGift("g1", "Scarf", "p1", "o1", 2025, date(2025, 12, 25), what="Scarf")
    store.update_archived_gift(gift)
    kwargs = client.pages.update.call_args.kwargs
    assert kwargs["page_id"] == "g1"
    assert kwargs["properties"]["Year"] == {"number": 2025.0}
    assert kwargs["properties"]["Given on"] == {"date": {"start": "2025-12-25"}}


def test_occasion_reads_closed_for_and_tolerates_missing_column() -> None:
    from gift_manager.integrations.notion.mappers import page_to_occasion

    page = {
        "id": "o1",
        "properties": {
            "Closed for": {"type": "multi_select", "multi_select": [{"name": "2026"}]},
        },
    }
    assert page_to_occasion(page).closed_for == ("2026",)
    assert page_to_occasion({"id": "o2", "properties": {}}).closed_for == ()
