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
        notes=nc.plain_text(props.get("Notes")),
        closed_for=tuple(nc.multi_select_names(props.get("Closed for"))),
    )


def page_to_person(page: dict[str, Any]) -> Person:
    props = page.get("properties") or {}
    return Person(
        person_id=str(page.get("id", "")),
        name=nc.plain_text(props.get("Name")),
        birthday=_iso_date(nc.date_start(props.get("Birthday"))),
        # "Occasions" was renamed "Gift occasions"; read whichever exists.
        occasion_ids=tuple(nc.relation_ids(props.get("Gift occasions") or props.get("Occasions"))),
        card_occasion_ids=tuple(nc.relation_ids(props.get("Card occasions"))),
        sort_order=_int_or_none(nc.number_value(props.get("Sort order"))),
        active=_checkbox(props, "Active", True),
        is_self=_checkbox(props, "Is self", False),
        askable_for_wish_list=_checkbox(props, "Askable for wish list", True),
        is_group=_checkbox(props, "Is group", False),
        member_ids=tuple(nc.relation_ids(props.get("Members"))),
        done_for=tuple(nc.multi_select_names(props.get("Done for"))),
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
        added_at=created,
        price=nc.number_value(props.get("Price")),
        notion_url=str(page.get("url") or ""),
        link=nc.url_value(props.get("Link")),
        ask_from_person_ids=tuple(nc.relation_ids(props.get("Ask from"))),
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
        link=nc.url_value(props.get("Link")),
        ask_from_person_ids=tuple(nc.relation_ids(props.get("Ask from"))),
        # Archiving creates a new row, so its created time is when it was archived.
        archived_at=str(page.get("created_time") or ""),
    )


def idea_to_properties(idea: Idea) -> dict[str, Any]:
    return {
        "Gift idea": nc.title_value(idea.title),
        "Gifts for": nc.relation_prop([idea.recipient_id] if idea.recipient_id else []),
        "Purchased": nc.checkbox_prop(idea.purchased),
        "Occasion": nc.relation_prop([idea.occasion_id] if idea.occasion_id else []),
        "Year": nc.number_or_clear(idea.year),
        "Notes": nc.rich_text_value(idea.notes),
        "Link": nc.url_prop(idea.link),
        "Price": nc.number_or_clear(idea.price),
        "Ask from": nc.relation_prop(list(idea.ask_from_person_ids)),
    }


def occasion_to_properties(occasion: Occasion) -> dict[str, Any]:
    """Every Occasions column the app edits. Month/Day only matter for fixed dates."""
    fixed = occasion.date_source == "fixed"
    return {
        "Occasion": nc.title_value(occasion.name),
        "Date source": nc.select_value(occasion.date_source),
        "Month": nc.number_or_clear(occasion.month if fixed else None),
        "Day": nc.number_or_clear(occasion.day if fixed else None),
        "Active": nc.checkbox_prop(occasion.active),
        "Notes": nc.rich_text_value(occasion.notes),
    }


def person_to_properties(person: Person) -> dict[str, Any]:
    """Columns editable from the People page. "Done for" (set from the board) and the
    inverse relations (Groups, Ideas, Archived gifts) are left alone."""
    gift_occasions = nc.relation_prop(list(person.occasion_ids))
    return {
        "Name": nc.title_value(person.name),
        "Birthday": nc.date_or_clear(person.birthday.isoformat() if person.birthday else None),
        # Older workspaces still call it "Occasions"; the store drops whichever is missing.
        "Gift occasions": gift_occasions,
        "Occasions": gift_occasions,
        "Card occasions": nc.relation_prop(list(person.card_occasion_ids)),
        "Sort order": nc.number_or_clear(person.sort_order),
        "Active": nc.checkbox_prop(person.active),
        "Is self": nc.checkbox_prop(person.is_self),
        "Askable for wish list": nc.checkbox_prop(person.askable_for_wish_list),
        "Is group": nc.checkbox_prop(person.is_group),
        "Members": nc.relation_prop(list(person.member_ids) if person.is_group else []),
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
        "Link": nc.url_prop(gift.link),
        "Ask from": nc.relation_prop(list(gift.ask_from_person_ids)),
    }
