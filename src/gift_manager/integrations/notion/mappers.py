"""Convert Notion pages to models and back (v2 schema: Occasions, People, Ideas, Archived gifts)."""

from __future__ import annotations

from datetime import date
from typing import Any

from gift_manager.integrations.notion import client as nc
from gift_manager.models import ArchivedGift, Idea, Occasion, Person


def _iso_date(raw: str | None) -> date | None:
    return date.fromisoformat(raw[:10]) if raw else None


def _int_or_none(value: float | None) -> int | None:
    return None if value is None else int(value)


def _first(ids: list[str]) -> str | None:
    return ids[0] if ids else None


def _checkbox(props: dict[str, Any], name: str, default: bool) -> bool:
    return nc.checkbox_value(props.get(name)) if name in props else default


def _text_or_number(props: dict[str, Any], name: str) -> str:
    """Size/Color are text columns; tolerate a number column too."""
    prop = props.get(name)
    num = nc.number_value(prop)
    if num is not None:
        return str(int(num)) if float(num).is_integer() else str(num)
    return nc.plain_text(prop)


def _details(props: dict[str, Any]) -> dict[str, Any]:
    """Shared detail columns on Ideas and Archived gifts (missing columns → defaults)."""
    priority = nc.select_name(props.get("Priority"))
    return {
        "link": nc.url_value(props.get("Link")),
        "alt_link": nc.url_value(props.get("Alt link")),
        "size": _text_or_number(props, "Size"),
        "color": _text_or_number(props, "Color"),
        "quantity": _int_or_none(nc.number_value(props.get("Quantity"))),
        "price": nc.number_value(props.get("Price")),
        "priority": priority if priority in ("High", "Medium") else "",
        "recurring": nc.checkbox_value(props.get("Recurring")),
        "with_person_ids": tuple(nc.relation_ids(props.get("With"))),
        "ask_from_person_ids": tuple(nc.relation_ids(props.get("Ask from"))),
    }


def _details_to_properties(row: Idea | ArchivedGift) -> dict[str, Any]:
    return {
        "Link": nc.url_prop(row.link),
        "Alt link": nc.url_prop(row.alt_link),
        "Size": nc.rich_text_value(row.size),
        "Color": nc.rich_text_value(row.color),
        "Quantity": nc.number_or_clear(row.quantity),
        "Price": nc.number_or_clear(row.price),
        "Priority": nc.select_value(row.priority),
        "Recurring": nc.checkbox_prop(row.recurring),
        "With": nc.relation_prop(list(row.with_person_ids)),
        "Ask from": nc.relation_prop(list(row.ask_from_person_ids)),
    }


def page_to_occasion(page: dict[str, Any]) -> Occasion:
    props = page.get("properties") or {}
    source = nc.select_name(props.get("Date source")) or "fixed"
    if source not in ("fixed", "person_birthday"):
        source = "fixed"
    return Occasion(
        occasion_id=str(page.get("id", "")),
        name=nc.plain_text(props.get("Occasion")),
        date_source=source,  # type: ignore[arg-type]
        month=_int_or_none(nc.number_value(props.get("Month"))),
        day=_int_or_none(nc.number_value(props.get("Day"))),
        active=_checkbox(props, "Active", True),
        notion_url=str(page.get("url") or ""),
    )


def page_to_person(page: dict[str, Any]) -> Person:
    props = page.get("properties") or {}
    return Person(
        person_id=str(page.get("id", "")),
        name=nc.plain_text(props.get("Name")),
        birthday=_iso_date(nc.date_start(props.get("Birthday"))),
        occasion_ids=tuple(nc.relation_ids(props.get("Occasions"))),
        sort_order=_int_or_none(nc.number_value(props.get("Sort order"))),
        active=_checkbox(props, "Active", True),
        is_self=_checkbox(props, "Is self", False),
        askable_for_wish_list=_checkbox(props, "Askable for wish list", True),
        is_group=_checkbox(props, "Is group", False),
        member_ids=tuple(nc.relation_ids(props.get("Members"))),
        notion_url=str(page.get("url") or ""),
    )


def page_to_idea(page: dict[str, Any]) -> Idea:
    props = page.get("properties") or {}
    created = str(page.get("created_time") or "")
    return Idea(
        idea_id=str(page.get("id", "")),
        title=nc.plain_text(props.get("Gift idea")),
        recipient_id=_first(nc.relation_ids(props.get("Gifts for"))) or "",
        purchased=nc.checkbox_value(props.get("Purchased")),
        occasion_id=_first(nc.relation_ids(props.get("Occasion"))),
        year=_int_or_none(nc.number_value(props.get("Year"))),
        notes=nc.plain_text(props.get("Notes")),
        added_year=int(created[:4]) if created[:4].isdigit() else None,
        notion_url=str(page.get("url") or ""),
        **_details(props),
    )


def page_to_archived_gift(page: dict[str, Any]) -> ArchivedGift:
    props = page.get("properties") or {}
    return ArchivedGift(
        gift_id=str(page.get("id", "")),
        name=nc.plain_text(props.get("Name")),
        recipient_id=_first(nc.relation_ids(props.get("Gifts for"))) or "",
        occasion_id=_first(nc.relation_ids(props.get("Occasion"))),
        year=_int_or_none(nc.number_value(props.get("Year"))),
        given_on=_iso_date(nc.date_start(props.get("Given on"))),
        # Name is the gift itself; older rows kept it in the legacy What column.
        what=nc.plain_text(props.get("What")) or nc.plain_text(props.get("Name")),
        purchased=nc.checkbox_value(props.get("Purchased")),
        notes=nc.plain_text(props.get("Notes")),
        notion_url=str(page.get("url") or ""),
        from_person_ids=tuple(nc.relation_ids(props.get("From"))),
        **_details(props),
    )


def idea_to_properties(idea: Idea) -> dict[str, Any]:
    return {
        "Gift idea": nc.title_value(idea.title),
        "Gifts for": nc.relation_prop([idea.recipient_id] if idea.recipient_id else []),
        "Purchased": nc.checkbox_prop(idea.purchased),
        "Occasion": nc.relation_prop([idea.occasion_id] if idea.occasion_id else []),
        "Year": nc.number_or_clear(idea.year),
        "Notes": nc.rich_text_value(idea.notes),
        **_details_to_properties(idea),
    }


def archived_gift_to_properties(gift: ArchivedGift) -> dict[str, Any]:
    return {
        "Name": nc.title_value(gift.name or gift.what or "Gift"),
        "Gifts for": nc.relation_prop([gift.recipient_id] if gift.recipient_id else []),
        "Occasion": nc.relation_prop([gift.occasion_id] if gift.occasion_id else []),
        "Year": nc.number_or_clear(gift.year),
        "Given on": nc.date_or_clear(gift.given_on.isoformat() if gift.given_on else None),
        "What": nc.rich_text_value(gift.what),
        "Purchased": nc.checkbox_prop(gift.purchased),
        "Notes": nc.rich_text_value(gift.notes),
        "From": nc.relation_prop(list(gift.from_person_ids)),
        **_details_to_properties(gift),
    }
