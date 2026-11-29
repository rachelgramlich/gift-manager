# UI acceptance checklist (implementation vs approved mockup)

Use after a UI change. Compare **approved** file in `docs/images/` (see [ARCHITECTURE.md](./ARCHITECTURE.md)) to the running app at http://127.0.0.1:8766 or PR screenshots.

## Season board

- [ ] Sidebar: Occasion select, Year control, Close past seasons, timezone caption
- [ ] Page title reflects occasion + year, with countdown
- [ ] One card per recipient on this occasion, in Sort order; groups show members
- [ ] Card shows name, countdown/past badge, bought vs open count
- [ ] Each idea row: purchased control, title, optional link, ask-from hint, notes, archive
- [ ] Add idea per recipient (optional link + who to ask)
- [ ] Gift history: recipient filter, newest first

## Setup

- [ ] Page title and intro copy pointing to `just wizard`
- [ ] Link buttons: Notion hub, integrations, GitHub
- [ ] Status checklist (Notion key, demo mode, sign-in, feedback) + live connection check

## Global

- [ ] Palette and density reasonably match approved mockup (note intentional diffs in PR)
- [ ] Desktop wide layout usable; no broken widgets on sample data (`just demo`)

## Sign-off (owner)

| Field | Value |
|-------|--------|
| Approved mockup file(s) | |
| Compared on (date) | |
| **Implementation matches** | Yes / No — notes: |