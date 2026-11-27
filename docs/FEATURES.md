# Gift List Hub — feature scope

**Product:** Gift List Wizard · **UI:** mockup-gated (see [UI_APPROVAL_WORKFLOW.md](./UI_APPROVAL_WORKFLOW.md))

## v1 — Season board (Notion-backed target)

- Sidebar: **Occasion** + **Year**; **Close past seasons**; link to **Setup Wizard**.
- Main: people who have a **Person Occasions** mapping for that occasion.
- Per person: **Preferences** caption; gift ideas with **Purchased** checkbox (visible until season closes); add idea inline.
- **Gift history** section with person filter (read-only log).
- Auto-close past seasons → **Purchased** → **Gifts Given**; archive all season rows.
- **Source of truth:** **Notion** (five `[GLH]` databases). **Local JSON** for dev until `STORE=notion` ships.
- Streamlit on port **8766**; develop in Cursor.

**v1 does not include:** movable-feast date math, reaction field, family/friend Relationship column, mobile-native app.

## v1.1 — Notion store

- Read/write all five databases from Streamlit (maintenance-hub client pattern).

## v2 (candidate)

- Manage people / Person Occasions in-app.
- Wish list public share link.
- Streamlit Cloud household deploy.

## UI delivery rule

No feature UI is **done** until:

1. You **approve** a committed mockup under `docs/images/`, and  
2. Agent sign-off on [UI_ACCEPTANCE.md](./UI_ACCEPTANCE.md) passes against that mockup.

## Revision log

| Date | Change |
|------|--------|
| 2026-11-27 | Initial scope + mockup-gated workflow |