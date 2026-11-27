# gift-list-hub

**Gift List Wizard** — gift ideas per occasion and person, plus a **Gifts Given** history log. Notion is the source of truth (same pattern as [home-maintenance-hub](https://github.com/rachelgramlich/home-maintenance-hub)).

Repository: https://github.com/rachelgramlich/gift-list-hub

**New here?** Follow [docs/SETUP_WIZARD.md](docs/SETUP_WIZARD.md) (phases 0–7). **UI:** approve mockups in [docs/images/](docs/images/) per [UI_APPROVAL_WORKFLOW.md](docs/UI_APPROVAL_WORKFLOW.md), then agents iterate until the app matches.

## Quick start

```bash
just setup
just init-local-data
just ui
```

Open http://127.0.0.1:8766 — local JSON under `.local/gift_list_hub/data.json`.

## Notion

Gift Hub page and `[GLH]` databases are in your workspace. See [docs/NOTION_SETUP.md](docs/NOTION_SETUP.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

Connect your Notion integration to the hub page, copy IDs into `.env`, set `STORE=notion` (Notion client landing in v1.1).

## Behavior

- **Occasions** are general types (Birthday, Christmas); **Year** scopes the active list.
- **Person Occasions** maps who gets which occasion types.
- **Current Items** stay visible (purchased or not) until the occasion end date passes.
- After that, **purchased** items copy into **Gifts Given** and all season rows archive.