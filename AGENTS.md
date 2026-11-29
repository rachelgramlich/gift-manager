# Agent instructions (gift_manager)

## UI work — mockup gate (required)

Follow [docs/UI_APPROVAL_WORKFLOW.md](docs/UI_APPROVAL_WORKFLOW.md).

1. **No canonical UI** without an owner-approved mockup in `docs/images/` recorded in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
2. **Mockup loop:** produce/revise PNG mockups until the owner replies with explicit approval (e.g. `Approved: mockup v1 season board`).
3. **Implementation loop:** build Streamlit UI; self-check [docs/UI_ACCEPTANCE.md](docs/UI_ACCEPTANCE.md); iterate until the owner confirms implementation matches the approved mockup.
4. Attach **screenshots** (browser or `computerUse`) when asking for UI review.

Non-UI work (domain, Notion store, tests) is not mockup-gated but should not fight approved visuals.

## Verify before push

```bash
just check
```

`just check` runs ruff lint, `ruff format --check`, and pytest. `just setup` installs a
pre-push hook that runs it automatically, and GitHub Actions runs the same checks (`just ci`,
plus actionlint) on every PR and push to `main`. Fix failures with `just lint` / `just format`.
The ruff `rev` in `.pre-commit-config.yaml` must match the `ruff>=` floor in `pyproject.toml`.

## Labels (when using GitHub backlog)

| Item | Value |
|------|--------|
| Backlog label | `gift-list-hub` |
| Area labels | `glh-area-ui`, `glh-area-store`, `glh-area-domain`, `glh-area-notion` |

| Area | Files |
|------|--------|
| **ui** | `src/gift_manager/ui/` |
| **store** | `src/gift_manager/store/` |
| **domain** | `src/gift_manager/domain/` |
| **notion** | `docs/NOTION_SETUP.md`, `src/gift_manager/integrations/notion/` |

## User workflow

`just ui` → port **8766** (`just demo` for sample data). First-time: `just wizard` / [docs/SETUP_WIZARD.md](docs/SETUP_WIZARD.md).
