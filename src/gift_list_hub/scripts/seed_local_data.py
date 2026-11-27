from __future__ import annotations

import json

from gift_list_hub.config import get_settings


def main() -> None:
    settings = get_settings()
    path = settings.local_data_path
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "occasions": [
            {
                "occasion_id": "occ-birthday",
                "name": "Birthday",
                "date_source": "person_birthday",
                "active": True,
            },
            {
                "occasion_id": "occ-christmas",
                "name": "Christmas",
                "date_source": "fixed",
                "month": 12,
                "day": 25,
                "active": True,
            },
        ],
        "people": [
            {
                "person_id": "p-self",
                "name": "Self",
                "preferences": "Books, cozy socks, nice pantry staples.",
                "active": True,
                "is_self": True,
            },
            {
                "person_id": "p-alex",
                "name": "Alex",
                "birthday": "1988-07-12",
                "preferences": "Likes cooking gear; no clutter.",
                "active": True,
                "is_self": False,
            },
        ],
        "person_occasions": [
            {"mapping_id": "m1", "person_id": "p-self", "occasion_id": "occ-christmas"},
            {"mapping_id": "m2", "person_id": "p-alex", "occasion_id": "occ-christmas"},
            {"mapping_id": "m3", "person_id": "p-alex", "occasion_id": "occ-birthday"},
        ],
        "current_items": [
            {
                "item_id": "i1",
                "title": "Carbon steel pan",
                "person_id": "p-alex",
                "occasion_id": "occ-christmas",
                "year": 2025,
                "purchased": True,
                "link": "",
                "notes": "",
                "archived": False,
            },
            {
                "item_id": "i2",
                "title": "Cookbook: Salt Fat Acid Heat",
                "person_id": "p-alex",
                "occasion_id": "occ-christmas",
                "year": 2025,
                "purchased": False,
                "link": "",
                "notes": "",
                "archived": False,
            },
        ],
        "gifts_given": [],
    }
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Wrote sample data to {path}")


if __name__ == "__main__":
    main()