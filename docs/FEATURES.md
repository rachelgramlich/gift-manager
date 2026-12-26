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
- **＋ Add idea** button floating on every page: add an idea for anyone in People (including
  card-only and inactive people), with no occasion needed. Shows the ideas they already have.
- **Ideas** page: every open and bought idea for everyone, any time of year, including people with
  no gift occasion. Filter by person; add, edit, move or archive ideas. Buying stays on the board.
  Each card also expands to archived gifts and ideas, grouped by occasion, most recent first.
- **Gift history** lives on the Ideas page, not the board: each person's card has it, with Unarchive to move a gift back to Ideas. The pencil edits a row (gift, for, from, occasion, year, given on, link, notes, given/idea) or deletes it (Notion trash); **Add a past gift** (bottom of the Ideas page) records an old or received gift.
- **People** page: add and edit People rows.
- **Occasions** page: add and edit Occasions (name, fixed date or each person's birthday, notes, Active).
- **Ask list** page: pick Ask from people/groups (a group also matches its members), whose wish list (you or a group you're in) and the occasion; tick the ideas to include; copy a plain-text list (title, price, note, link; no indentation so it survives pasting, tracking params trimmed from links) or open it in your mail app. Read-only; bought ideas are left out. Approved mockup: `docs/images/ask-list-mockup-approved.png`.
- Idea edit panel can move an idea to another recipient (**For**).
- Auto-close on load: purchased ideas → Archived gifts after the occasion date.
- **Setup** page: connection status and links. `just wizard` does the one-time setup.
- Optional Google sign-in with an email allowlist (household deploy).
- `just demo`: sample data, no Notion.

**Not included yet:** movable-feast dates, public wish-list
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