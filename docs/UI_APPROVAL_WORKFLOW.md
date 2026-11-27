# UI approval workflow — Gift List Wizard

Same discipline as **home-maintenance-hub** (approved mockup C in `docs/images/` before UI parity work is “done”), extended with an explicit **two-loop** process: **you approve visuals**, then **agents iterate implementation** until they match.

---

## Loop 1 — Mockups (owner approval gate)

**Goal:** Frozen visual target before non-trivial UI coding.

| Step | Owner | Agent |
|------|-------|-------|
| 1. Brief | Describe screens, density, tone (or say “like maintenance hub but warmer”) | Summarize in issue/PR |
| 2. Candidates | — | Produce 1–3 mockups → `docs/images/ui-mockup-v{N}-*.png` |
| 3. Review | Comment: changes (layout, copy, colors, missing states) **or** “**Approved: mockup v{N}**” | Revise mockups only; **no** feature UI commits that conflict with pending mockup |
| 4. Lock | Approval phrase recorded in [ARCHITECTURE.md](./ARCHITECTURE.md) revision log | Rename/copy to `ui-mockup-v{N}-approved.png` (or keep filename + approval note) |

**Iteration:** Repeat steps 2–3 until you explicitly approve. Partial approval (“approve sidebar only”) → agent splits mockups per screen.

**Artifacts:**

- `docs/images/ui-mockup-v*-candidate*.png` — in review  
- `docs/images/ui-mockup-v*-approved.png` — canonical (or single file with approval date in ARCHITECTURE)

**Empty / loading / error states:** Include in mockups when you care about them; otherwise agent proposes addendum mockup before implementing those states.

---

## Loop 2 — Implementation parity (agent iteration)

**Goal:** Running Streamlit matches the **approved** mockup(s).

| Step | Agent | Owner |
|------|-------|-------|
| 1. Build | Implement against [FEATURES.md](./FEATURES.md) + approved PNG | — |
| 2. Self-check | Walk [UI_ACCEPTANCE.md](./UI_ACCEPTANCE.md); attach screenshot(s) to PR or chat | — |
| 3. Review | — | Compare live app or PR screenshots to approved mockup |
| 4. Feedback | Fix deltas (spacing, labels, order, missing widgets) | Repeat until you say **implementation matches** |

**Iteration:** Agents continue commits + screenshots until you confirm parity (or approve documented intentional diffs in ARCHITECTURE).

**Do not** mark UI issues closed or call v1 UI “shipped” without your parity sign-off.

---

## What agents must do (summary)

1. **Before** large UI work: check ARCHITECTURE for approved mockup; if none, **mockups first**.
2. **During** UI work: small steps; screenshot after meaningful changes; run `just check`.
3. **Before** asking you to sign off: fill UI_ACCEPTANCE checklist honestly.
4. **After** your mockup approval: treat PNG as source of truth over verbal descriptions.

See [AGENTS.md](../AGENTS.md) for repo-specific agent rules.

---

## Current mockup status

| Screen | Candidate | Approved |
|--------|-----------|----------|
| Season board | `ui-mockup-v1-season-board.png` | **Pending your review** |
| Setup Wizard | `ui-mockup-v1-setup-wizard.png` | **Pending your review** |

**Your move:** Reply with tweaks or: `Approved: mockup v1 season board` / `Approved: mockup v1 setup wizard` / approve both.