# Gift Manager — architecture

**Package:** `gift_manager` · **Stack:** Python 3.12+ · Streamlit · Notion (source of truth) ·
`just` / `uv` / `pytest`

Mirrors **maintenance-manager**: hub page, Notion data sources, domain logic in pure Python,
a thin store layer, Streamlit UI.

---

## 1. Concepts (v2)

| Concept | Meaning |
|---------|---------|
| **Occasion** | General type: Birthday, Christmas, … (not "Christmas 2025") |
| **Recipient** | A row in People: a person, or a group (`Is group` + `Members`) |
| **Idea** | A gift idea for one recipient. Not tied to an occasion until purchased |
| **Purchase** | Ticking *Purchased* stamps the idea with the board's Occasion + Year |
| **Archived gift** | History: purchased ideas after the occasion passes, plus ideas archived by hand |

Which recipients appear on an occasion board comes from **People → Occasions** (relation);
the v1 Person Occasions table is gone. **Order:** fixed-date holidays use People → Sort order
(blank last, then name); Birthday sorts by birthday month/day, with Sort order as tiebreaker
(no birthday last).

---

## 2. Dates and closing

```text
occasion_end(recipient, occasion, year):
  fixed            → date(year, Month, Day)
  person_birthday  → recipient's Birthday in `year` (Feb 29 → Feb 28); None for groups
```

A season is **open** while `today <= end` (timezone `America/New_York` by default). With no end
date it stays open until the calendar year is over.

**Close** (on first load each session + "Close past seasons" button): every purchased idea whose
occasion has passed → one **Archived gifts** row (`Purchased = true`, `Given on` = end date) and
the idea is moved to Notion's trash. Unpurchased ideas are never auto-archived.

**Archive by hand** (board button): idea → Archived gifts with `Purchased = false`, then trashed.

---

## 3. Notion schema (v2)

### `[GLM] Occasions`
Occasion (title) · Date source (select: `fixed` | `person_birthday`) · Month · Day (number) ·
Active (checkbox) · Notes · Closed for (multi-select of years, e.g. `2026`: holiday marked
done with "Mark <holiday> done", so the board opens on the next occasion; optional, the app reads
it as empty when the column is missing)

### `[GLM] People`
Name (title) · Birthday (date) · Gift occasions (relation → Occasions; formerly "Occasions",
the app reads either name) · Card occasions (relation → Occasions: they get a card) ·
Sort order (number) ·
Active · Is self · Is group · Askable for wish list (checkbox) · Members / Groups (self-relation) ·
Done for (multi-select, e.g. `Christmas 2026`: person checked off for that occasion + year
from the board; open ideas are kept; `Christmas 2026 card` = card sent)

Card-only for an occasion = in Card occasions but not Gift occasions → compact "✉️ Card only"
list below the gift cards. In both → normal gift card with a "✉️ Card sent" tick.

### `[GLM] Ideas`
Gift idea (title) · Gifts for (relation → People, first one used) · Purchased (checkbox) ·
Occasion (relation) · Year (number) · Link (url) · Price (number, filled from the link) · Ask from (relation → People: who you could
suggest it to) · Notes. Occasion/Year are stamped when purchased; an open idea may also be
pre-tagged with an Occasion, and then shows only on that board.

### `[GLM] Archived gifts`
Name (title: the gift) · Gifts for · From (relation → People: who gave it to you) · Occasion ·
Year · Given on (date) · Link · Ask from · Purchased (true = given, false = archived idea) ·
Notes · What (legacy text; the app reads it, falling back to Name). Archiving copies every
Ideas field.

---

## 4. Repo layout

```text
src/gift_manager/
  config.py                 # Settings (.env / .streamlit/secrets.toml)
  models.py                 # Occasion, Person, Idea, ArchivedGift
  domain/season.py          # end dates, open/past
  domain/board.py           # who's on a board, which ideas show, closing, archiving
  integrations/notion/      # client helpers + page ↔ model mappers
  store/base.py             # GiftStore protocol
  store/notion.py           # Notion implementation
  store/cached.py           # 60 s read cache, cleared on every write
  store/memory.py           # tests + demo mode (GIFT_MANAGER_DEMO=1 / `just demo`)
  feedback.py               # optional GitHub-issue feedback
  ui/app.py                 # Streamlit entry: season board
  ui/setup_page.py          # Setup status page
  ui/auth.py                # optional Google sign-in + email allowlist
src/gift_list_hub/ui/app.py # legacy Streamlit Cloud path, forwards to gift_manager
tests/
```

## 5. Movable feasts (later)

Hanukkah, Easter, etc. can add `Date source = manual_year` with optional **End date** on Person Occasions for that year only — out of v1 scope.

---

## 6. UI delivery model (mockup → approval → parity)

Two loops, documented in [UI_APPROVAL_WORKFLOW.md](./UI_APPROVAL_WORKFLOW.md):

```mermaid
flowchart LR
  subgraph loop1 [Loop 1 Owner]
    M[Mockup candidates]
    R[Owner review]
    A[Approved PNG locked]
    M --> R
    R -->|revise| M
    R -->|approve| A
  end
  subgraph loop2 [Loop 2 Agent]
    I[Implement Streamlit]
    C[UI_ACCEPTANCE checklist]
    P[Owner parity sign-off]
    A --> I
    I --> C
    C -->|gaps| I
    C --> P
    P -->|no| I
  end
```

| Phase | Owner | Agent | Exit criterion |
|-------|-------|-------|----------------|
| **Mockup** | Review PNGs in `docs/images/` | Generate/revise candidates | Owner text: **Approved: mockup v…** |
| **Build** | Spot-check PRs / screenshots | Code + `just check` | UI_ACCEPTANCE self-check green |
| **Parity** | Compare app vs approved PNG | Fix deltas until match | Owner: **implementation matches** |

**Approved mockups (canonical):** [ui-mockup-v3-season-board-approved.png](./images/ui-mockup-v3-season-board-approved.png)
(Done checkbox, inline ✎ edit, "＋ More details"; approved 2026-11-29) and
[ui-mockup-v5-collapsible-cards-approved.png](./images/ui-mockup-v5-collapsible-cards-approved.png)
(cards collapsed by default, Show/Hide, Expand/Collapse all, two-line header; approved 2026-11-29), on top of
[ui-mockup-v2-season-board-approved.png](./images/ui-mockup-v2-season-board-approved.png)
(source `images/mockup-src/season-board-v2.html`). Layout approved 2026-11-29; palette
"A2 medium cornflower" chosen the same day. Owner requirement: the left nav must collapse
(especially on mobile).

| Token | Hex | Use |
|-------|-----|-----|
| Background | `#b8cdf4` | page background (pastel cornflower) |
| Sidebar | `#e8effc` | left nav |
| Cards / inputs | `#ffffff` | recipient cards, stat tiles, inputs |
| Primary | `#3461c1` | buttons, checkboxes, progress, links, selected pill |
| Soft primary | `#e1e9fb` | tags, chips, avatars |
| Text | `#1e2f55` | body text; muted `#5d6e93` |
| Attention | `#b4532a` on `#fbe4da` | "Needs a gift" tag only |


Agents must read [AGENTS.md](../AGENTS.md) before UI work.

---

## 7. Feature scope pointer

See [FEATURES.md](./FEATURES.md). Implementation sign-off uses [UI_ACCEPTANCE.md](./UI_ACCEPTANCE.md).

---

## 8. UI / UX alignment (target screens)

**v1 screens:**

1. **Season board** — sidebar season controls + per-recipient cards (approved mockup).
2. **People** — add and edit People rows (name, birthday, Gift/Card occasions, sort order, flags, group members); saves to Notion. Functional page like Setup ([desktop](./images/people-page-desktop.png), [phone](./images/people-page-phone.png)).
3. **Occasions** — add and edit Occasions rows (name, date source, month/day, notes, Active); same functional layout as People ([desktop](./images/occasions-page-desktop.png)).
4. **Ideas** — everyone's ideas regardless of occasion, plus archived gifts by occasion (v8 candidate: [phone](./images/ui-mockup-v8-ideas-page-phone-candidate.png), [desktop](./images/ui-mockup-v8-ideas-page-desktop-candidate.png)).
5. **Setup** — connection status and links (functional; no mockup planned unless you want one).

**Current implementation** is a functional v2 prototype; **visual parity** with approved mockups is tracked explicitly and is not considered complete until §6 Loop 2 passes.

---

## 9. Revision log

| Date | Change |
|------|--------|
| 2026-11-27 | Initial architecture + Notion schema |
| 2026-11-27 | Mockup-gated UI workflow; v1 UI candidates in `docs/images/` (**pending approval**) |
| 2026-11-29 | v2 schema (People.Occasions, groups, Ideas, Archived gifts); `gift_manager` package with Notion store; v2 season board mockup candidate |
| 2026-11-29 | Owner approved v2 season board layout; palette A2 medium cornflower (green rejected); collapsible nav required |
| 2026-11-29 | v6 card-only list + Card sent tick approved and built (People: Gift occasions rename, Card occasions) |
| 2026-11-29 | v5 collapsible cards approved ("I love this!") and built |
| 2026-11-29 | Schema trimmed by owner (no size/price/priority etc.); People.Done for added; v3 board approved (Done, inline edit, More details; no drawer) || 2026-12-17 | v7 "coming up" strip approved (option C of 3, "C"): date tiles for every occasion in the next 60 days, one tile per birthday; sidebar picker becomes "Plan ahead" ([phone mockup](./images/ui-mockup-v7-upcoming-strip-phone-approved.png)) |
| 2026-12-25 | v8 floating "＋ Add idea" button and form on every page, built as a candidate (**pending owner approval**): [phone](./images/ui-mockup-v8-add-idea-phone-candidate.png), [desktop](./images/ui-mockup-v8-add-idea-desktop-candidate.png) |
| 2026-12-26 | v8 also adds an Ideas page (owner: "I want a view into everyone at any time too"), built as a candidate (**pending owner approval**) |
| 2026-12-26 | Gift history removed from the season board (owner: "I hate the archived idea section on the main page"); it is now per person on the Ideas page |
