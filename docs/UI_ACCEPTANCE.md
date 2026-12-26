# UI acceptance checklist (implementation vs approved mockup)

Use after a UI change. Compare **approved** file in `docs/images/` (see [ARCHITECTURE.md](./ARCHITECTURE.md)) to the running app at http://127.0.0.1:8766 or PR screenshots.

## Season board

- [x] Sidebar: brand, page links, Occasion pills, Year stepper, Close past seasons, Notion link, today caption
- [x] Sidebar collapses (built-in toggle); starts collapsed on phones
- [x] Page title reflects occasion + year, with countdown pill
- [x] Stats row: recipients, people covered, gifts bought, ideas still open
- [x] One card per recipient: holidays in Sort order, birthdays by date; groups show members
- [x] Card: avatar, name, status tag (Your list / Covered / Needs a gift / Past), meta line, progress bar
- [x] Each idea row: purchased control, title, optional link, ask-from chip, notes, archive (one line on phones)
- [x] Add idea per recipient, with "＋ More details" (Link, Ask from, Occasion, Notes)
- [x] ✎ inline edit per idea: Gift idea, Link, Ask from, Occasion, Notes; Save / Cancel / Archive
- [x] Done checkbox per person (not on your own list); Done section at the bottom with Undo; each done person expands (same show/hide toggle) to show their gifts
- [x] Card header on two lines (name + tag; counts + Done) so nothing overlaps
- [x] Cards collapsed by default with a one-line peek; "Show/Hide N ideas"; Expand all / Collapse all
- [x] Open card: every idea row shows in full (no inner scroll box, which clipped rows on phones); add box below the list
- [x] No gift row (or card-only / done row) shows its own scrollbar, phone or desktop
- [x] "✉️ Card only" list (N of M sent) below gift cards: checkbox, name, group members, Sent/To send; date + date order on Birthday
- [x] "✉️ Card sent" tick beside Done on gift cards whose Card occasions include this occasion; "cards sent" stat
- [x] Year defaults to the next time the occasion comes around
- [x] No gift history on the board; it moved to the Ideas page (owner request, 2026-12-26)

## Setup

- [ ] Page title and intro copy pointing to `just wizard`
- [ ] Link buttons: Notion hub, integrations, GitHub
- [ ] Status checklist (Notion key, demo mode, sign-in, feedback) + live connection check

## Ideas page

- [x] One card per active person (plus inactive people with ideas), person filter, Expand/Collapse all
- [x] Open card: every idea with ✎ edit, and the add box; no Purchased box
- [x] "Show N archived" per person: grouped by occasion + year, most recent first, with ✎ and Unarchive

## Global

- [x] "＋ Add idea" floats bottom right on every page; opens a form with For, Gift idea, More details
- [x] Palette (cornflower A2) and density match approved mockup (see intentional diffs below)
- [x] Desktop wide layout and 375px phone layout usable on sample data (`just demo`)

**Intentional diffs from the mockup (2026-11-29):** Streamlit's own checkbox, input and
expander styling; the archive control is an icon button; "people covered" counts recipients
other than yourself (mockup sample showed 2 / 5).

## Sign-off (owner)

| Field | Value |
|-------|--------|
| Approved mockup file(s) | `ui-mockup-v2-season-board-approved.png`, `ui-mockup-v3-season-board-approved.png` |
| Compared on (date) | 2026-11-29 (agent self-check; owner sign-off pending) |
| **Implementation matches** | Yes / No — notes: |