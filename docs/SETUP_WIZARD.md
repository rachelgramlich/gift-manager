# Gift List Wizard — setup checklist

Manual steps in order. Check boxes as you go (in Notion, GitHub, or print this page).

**Repo:** https://github.com/rachelgramlich/gift-list-hub  
**Notion hub:** https://app.notion.com/p/425eab9e05398143a195c4548b6b5aaa

---

## Phase 0 — Accounts you already use

You need the same pieces as **grocery-hub** / **home-maintenance-hub**:

- [ ] GitHub account with push access to `rachelgramlich/gift-list-hub`
- [ ] Notion workspace with **Gift Hub** visible
- [ ] (Optional later) Streamlit Community Cloud login

---

## Phase 1 — Clone and local tooling

- [ ] **Clone**

  ```bash
  git clone https://github.com/rachelgramlich/gift-list-hub.git
  cd gift-list-hub
  ```

- [ ] **Install tooling** (same as maintenance hub)

  ```bash
  brew install just uv   # if needed
  just setup
  ```

- [ ] **Seed local demo data** (no Notion yet)

  ```bash
  just init-local-data
  just ui
  ```

- [ ] Open http://127.0.0.1:8766 — confirm sidebar **Occasion** / **Year** and a person section load.

---

## Phase 1b — Approve UI mockups (before polishing the app)

Product rule: **mockups first**, then implementation until it matches. See [UI_APPROVAL_WORKFLOW.md](./UI_APPROVAL_WORKFLOW.md).

- [ ] Open mockup candidates in `docs/images/` (linked from [ARCHITECTURE.md](./ARCHITECTURE.md) §6):
  - Season board — `ui-mockup-v1-season-board-candidate.jpg`
  - Setup Wizard — `ui-mockup-v1-setup-wizard-candidate.jpg`
- [ ] Reply with changes (colors, layout, density, copy) **or** approve, e.g. `Approved: mockup v1 season board`
- [ ] After approval: agents iterate Streamlit until [UI_ACCEPTANCE.md](./UI_ACCEPTANCE.md) passes and you confirm **implementation matches**

**Do not skip** this if you care about look-and-feel; backend/Notion work can proceed in parallel.

---

## Phase 2 — Notion integration (your token, not Cursor’s)

Cursor already created the hub and databases. The **Streamlit app** uses **your** integration.

1. [ ] Go to [My integrations](https://www.notion.so/my-integrations) → **New integration**
   - Name e.g. `Gift List Wizard`
   - Workspace: yours
   - Capabilities: **Read content**, **Update content**, **Insert content** (no comment required)

2. [ ] Copy the **Internal Integration Secret** (`secret_…`) — you will never paste this in chat.

3. [ ] Open **[Gift Hub](https://app.notion.com/p/425eab9e05398143a195c4548b6b5aaa)**  
   **⋯** (top right) → **Connections** → **Connect to** → choose `Gift List Wizard`

4. [ ] Confirm you see the five child databases under the hub ([GLH] Occasions, People, …).

---

## Phase 3 — Environment variables

- [ ] Copy env template:

  ```bash
  cp .env.example .env
  ```

- [ ] Edit `.env`:

  ```bash
  STORE=notion
  TIMEZONE=America/New_York
  NOTION_API_KEY=secret_…

  OCCASIONS_DS_ID=425eab9e-0539-8172-8236-000b1275bcb2
  PEOPLE_DS_ID=425eab9e-0539-8101-a2d1-000ba3fb9052
  PERSON_OCCASIONS_DS_ID=425eab9e-0539-81bf-9531-000bdcabdb7d
  CURRENT_ITEMS_DS_ID=425eab9e-0539-8171-8380-000b0e705a01
  GIFTS_GIVEN_DS_ID=425eab9e-0539-8113-aabb-000b5feeb3cb
  ```

  IDs are also in [NOTION_SETUP.md](./NOTION_SETUP.md). `collection://` prefix is optional (the app strips it).

- [ ] **Until Notion store ships (v1.1):** keep `STORE=local` for the UI; use Notion only for data entry via the app or Notion UI. Set `STORE=notion` after the next release implements `store/notion.py`.

---

## Phase 4 — People and occasion mapping

Do this in **Notion** (or in the app once Notion writes land).

### People

- [ ] Open **[GLH] People**
- [ ] Keep **Self** (`Is self` checked) for your wish list
- [ ] Add everyone you buy for: **Name**, **Birthday** (required for Birthday occasion), **Preferences** (one text field for interests, sizes, anti-preferences)

### Occasions catalog

- [ ] Open **[GLH] Occasions** — seeded: Birthday, Christmas, Valentine's Day  
- [ ] Add more as needed (`fixed` + Month/Day, or `person_birthday` for Birthday)
- [ ] **Hanukkah / Easter:** v1 uses fixed month/day only; movable feasts are a later enhancement (see [ARCHITECTURE.md](./ARCHITECTURE.md))

### Who gets which occasions

- [ ] Open **[GLH] Person Occasions**
- [ ] One row per pair, e.g. **Mapping** = `Alex · Christmas`
  - **Person** → Alex
  - **Occasion** → Christmas
- [ ] Repeat for every person × occasion you actually shop for (including **Self · Christmas** if you want a wish list on that holiday)

**Rule:** The Streamlit board only shows people who have a mapping row for the selected occasion.

---

## Phase 5 — First real season

Pick an upcoming holiday (e.g. Christmas + current year).

- [ ] In **[GLH] Current Items**, add ideas: **Gift idea**, **Person**, **Occasion**, **Year**
- [ ] Check **Purchased** when you buy — items stay on the list until the occasion **end date**
- [ ] **End dates:** Christmas = Dec 25 for everyone; Birthday = that person’s birthday in **Year**

After the end date (or **Close past seasons** in the app):

- [ ] **Purchased** rows copy to **[GLH] Gifts Given**
- [ ] All rows for that person × occasion × year get **Archived**

---

## Phase 6 — Streamlit Cloud (optional, household)

Mirror [home-maintenance-hub deployment](https://github.com/rachelgramlich/home-maintenance-hub/blob/main/docs/DEPLOYMENT.md):

- [ ] https://share.streamlit.io → **New app**
- [ ] Repo: `rachelgramlich/gift-list-hub`, branch `main`
- [ ] Main file: `src/gift_list_hub/ui/app.py`
- [ ] Python **3.12**
- [ ] **Secrets** (TOML): same keys as `.env` (`STORE`, `NOTION_*`, `TIMEZONE`)
- [ ] App visibility: **Private** + household logins (same pattern as maintenance v1)

- [ ] Smoke: occasion picker loads, add idea, toggle purchased, history section empty or shows past gifts

---

## Phase 7 — Day-to-day rhythm

| When | What |
|------|------|
| Hear a gift idea | Add **[GLH] Current Items** (or app **Add idea**) |
| Bought it | **Purchased** = on |
| After the holiday | App auto-closes past seasons; verify **[GLH] Gifts Given** |
| Next year | Same occasion + **new Year** — old items stay archived |

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| Integration cannot see databases | Re-connect integration on **Gift Hub** parent page |
| Person missing on board | Add **[GLH] Person Occasions** row for that occasion |
| Birthday season has no end date | Set **Birthday** on **People** |
| Ideas vanished but not in history | Season closed: only **Purchased** became gifts; unpurchased were archived |
| `STORE=notion` errors | Expected until v1.1 — use `local` or wait for Notion store PR |

---

## Quick reference

| Item | Location |
|------|----------|
| Architecture | [ARCHITECTURE.md](./ARCHITECTURE.md) |
| UI mockup workflow | [UI_APPROVAL_WORKFLOW.md](./UI_APPROVAL_WORKFLOW.md) |
| Notion IDs | [NOTION_SETUP.md](./NOTION_SETUP.md) |
| Local UI | `just ui` → port **8766** |
| Maintenance hub pattern | https://github.com/rachelgramlich/home-maintenance-hub |