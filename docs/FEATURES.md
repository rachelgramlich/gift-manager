# Gift Manager — feature scope

**UI:** mockup-gated (see [UI_APPROVAL_WORKFLOW.md](./UI_APPROVAL_WORKFLOW.md))

## v2 — Season board on Notion (built)

- Sidebar: **Occasion** (defaults to the next one coming up) + **Year**; **Close past seasons**;
  link to the Notion hub; optional feedback box and sign-out.
- Main: one card per recipient whose **Occasions** include the selected one. Fixed-date
  holidays use the manual **Sort order**; birthdays go by date, then Sort order.
  Groups show their members; your own row is labeled *wish list*.
- Per card: countdown badge, open ideas + ideas bought for this occasion/year, **Purchased**
  checkbox, link, "ask …" hint, notes, archive button, add idea (with optional link and
  who to ask).
- **Gift history** from Archived gifts with a recipient filter, newest archived first, and Unarchive to move a gift back to Ideas.
- Auto-close on load: purchased ideas → Archived gifts after the occasion date.
- **Setup** page: connection status and links. `just wizard` does the one-time setup.
- Optional Google sign-in with an email allowlist (household deploy).
- `just demo`: sample data, no Notion.

**Not included yet:** movable-feast dates, editing people/occasions in-app, public wish-list
share link, mobile layout polish.

## UI delivery rule

No feature UI is **done** until:

1. You **approve** a committed mockup under `docs/images/`, and  
2. Agent sign-off on [UI_ACCEPTANCE.md](./UI_ACCEPTANCE.md) passes against that mockup.

## Revision log

| Date | Change |
|------|--------|
| 2026-11-27 | Initial scope + mockup-gated workflow |
| 2026-11-29 | v2 scope (groups, Ideas, Archived gifts) built on Notion |