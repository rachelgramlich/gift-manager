# Gift List Hub — architecture

**Product:** Gift Hub · **Package:** `gift_list_hub`  
**Stack:** Python 3.12 · Streamlit · Notion (source of truth) · `just` / `uv` / `pytest`

Mirrors **home-maintenance-hub**: hub page, `[GLH]` database prefix, sparse history table, domain logic in pure Python, `STORE=local|notion`.

---

## 1. Concepts

| Concept | Meaning |
|---------|---------|
| **Occasion** | General type: Birthday, Christmas, … — not “Christmas 2025” |
| **Season** | One person × one occasion × one **Year** (e.g. Alex · Christmas · 2025) |
| **Current Items** | Gift ideas for an open season (checkbox **Purchased** still visible until close) |
| **Gifts Given** | Historical log after a season closes (like `[HMH] Completions`) |
| **Person Occasions** | Many-to-many: which people participate in which occasion types |

There is **no** “Relationship” (family/friend) column on People. Profile text lives in **Preferences** only.

---

## 2. When is a season open?

```text
occasion_end(person, occasion, year):
  if occasion.date_source == fixed:
    return date(year, occasion.month, occasion.day)
  if occasion.date_source == person_birthday:
    return birthday date in `year` from People.Birthday
```

Season is **open** while `today <= occasion_end` (timezone `America/New_York` by default).

**UI shows** all non-archived Current Items for that season regardless of Purchased.  
**On close** (auto on app load + manual “Close past seasons”):

1. Each **Purchased** item → one **Gifts Given** row (`What` = gift idea, `Given on` = occasion end or today).
2. All items for that season → `Archived = true` (unpurchased ideas disappear from the active board but stay in Notion).

---

## 3. Notion schema

### `[GLH] Occasions`

| Property | Type | Notes |
|----------|------|-------|
| Occasion | title | Birthday, Christmas, … |
| Date source | select | `fixed` \| `person_birthday` |
| Month / Day | number | Required for `fixed` |
| Active | checkbox | |
| Notes | text | Optional (e.g. movable feasts: document manual end date later) |

### `[GLH] People`

| Property | Type |
|----------|------|
| Name | title |
| Birthday | date | Required for Birthday occasion per person |
| Preferences | text | Catch-all interests / sizes / notes |
| Active | checkbox |
| Is self | checkbox | Wish list person |

### `[GLH] Person Occasions`

| Property | Type |
|----------|------|
| Mapping | title | e.g. `Alex · Christmas` |
| Person | relation |
| Occasion | relation |

### `[GLH] Current Items`

| Property | Type |
|----------|------|
| Gift idea | title |
| Person | relation |
| Occasion | relation |
| Year | number |
| Purchased | checkbox |
| Link | url |
| Notes | text |
| Archived | checkbox |

### `[GLH] Gifts Given`

| Property | Type |
|----------|------|
| Name | title | Short label |
| Person | relation |
| Occasion | relation |
| Year | number |
| Given on | date |
| What | text |
| Notes | text |

No reaction field.

---

## 4. Repo layout

```text
src/gift_list_hub/
  models.py
  config.py
  domain/season.py      # occasion_end, close_season
  store/base.py, local.py, factory.py
  ui/app.py
  scripts/seed_local_data.py
tests/test_season.py
```

**v1 Streamlit:** pick occasion + year → board by person → toggle Purchased → history → close past seasons. **UX is mockup-gated** (§6–§8).

**v1.1:** Notion store parity with maintenance-hub client pattern.

---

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

**Approved mockup (canonical):** none yet — candidates below await your approval.

**In review:**

| Screen | Candidate file |
|--------|----------------|
| Season board | [ui-mockup-v1-season-board-candidate.jpg](./images/ui-mockup-v1-season-board-candidate.jpg) |
| Setup Wizard | [ui-mockup-v1-setup-wizard-candidate.jpg](./images/ui-mockup-v1-setup-wizard-candidate.jpg) |

After approval, agent copies/renames to `ui-mockup-v1-*-approved.jpg` and records the date in the revision log.

Agents must read [AGENTS.md](../AGENTS.md) before UI work.

---

## 7. Feature scope pointer

See [FEATURES.md](./FEATURES.md). Implementation sign-off uses [UI_ACCEPTANCE.md](./UI_ACCEPTANCE.md).

---

## 8. UI / UX alignment (target screens)

**v1 screens:**

1. **Season board** — sidebar season controls + per-person gift list + history (primary mockup).
2. **Setup Wizard** — manual setup checklist + env snapshot (secondary mockup).

**Current implementation** is a functional prototype; **visual parity** with approved mockups is tracked explicitly and is not considered complete until §6 Loop 2 passes.

---

## 9. Revision log

| Date | Change |
|------|--------|
| 2026-11-27 | Initial architecture + Notion schema |
| 2026-11-27 | Mockup-gated UI workflow; v1 UI candidates in `docs/images/` (**pending approval**) |