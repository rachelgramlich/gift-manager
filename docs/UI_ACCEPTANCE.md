# UI acceptance checklist (implementation vs approved mockup)

Use after a UI change. Compare **approved** file in `docs/images/` (see [ARCHITECTURE.md](./ARCHITECTURE.md)) to the running app at http://127.0.0.1:8766 or PR screenshots.

## Season board

- [ ] Sidebar: Occasion select, Year control, Close past seasons, timezone caption
- [ ] Page title reflects occasion + year
- [ ] One expandable block per mapped person for this occasion
- [ ] Person block shows name, season open/past badge, end date, preferences caption
- [ ] Each idea row: purchased control, title, optional link
- [ ] Add idea + Save per person
- [ ] Gift history: person filter, chronological list

## Setup Wizard

- [ ] Page title and intro copy
- [ ] Link buttons: Notion hub, GitHub, integrations
- [ ] Environment snapshot metrics
- [ ] Manual checklist with visible status
- [ ] Full wizard markdown in expander

## Global

- [ ] Palette and density reasonably match approved mockup (note intentional diffs in PR)
- [ ] Desktop wide layout usable; no broken widgets on seed data (`just init-local-data`)

## Sign-off (owner)

| Field | Value |
|-------|--------|
| Approved mockup file(s) | |
| Compared on (date) | |
| **Implementation matches** | Yes / No — notes: |