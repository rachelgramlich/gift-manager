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

**v1 Streamlit:** pick occasion + year → board by person → toggle Purchased → history sidebar → close past seasons.

**v1.1:** Notion store parity with maintenance-hub client pattern.

---

## 5. Movable feasts (later)

Hanukkah, Easter, etc. can add `Date source = manual_year` with optional **End date** on Person Occasions for that year only — out of v1 scope.