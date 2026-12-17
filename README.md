# gift-manager

**Gift Manager**: gift ideas per person (and group), checked off per occasion, with a history of
what you gave. Notion is the source of truth; the UI is Streamlit (same pattern as
[maintenance-manager](https://github.com/rachelgramlich/maintenance-manager)).

Repository: https://github.com/rachelgramlich/gift-manager

## Quick start

```bash
just setup     # install deps (uv) + git hooks
just demo      # try it on sample data, no Notion needed → http://127.0.0.1:8766
just wizard    # one-time: paste your Notion integration secret, writes .streamlit/secrets.toml
just ui        # the real app on your Notion data → http://127.0.0.1:8766
just check     # lint + format check + tests (also runs on git push and in CI)
```

## How it works

- **People** (solo or groups) list the **Occasions** they celebrate. The board for an occasion
  shows everyone who has it: fixed-date holidays in your **Sort order**, birthdays by date
  (Sort order breaks ties).
- **Ideas** belong to a person and aren't tied to an occasion until you buy them. Ticking
  *purchased* stamps the idea with the selected occasion and year.
- After that occasion's date (Christmas = Dec 25; Birthday = that person's birthday), purchased
  ideas move to **Archived gifts** (your gift history). Unbought ideas stay for next time.
- You can archive an idea by hand when it's no longer relevant (✎ → Archive).
- Tick **Done** on a person to check them off for this occasion and year, even with ideas
  left; they move to a "Done" list at the bottom (stored in People → Done for).
- The board opens on whichever occasion comes up next. A holiday moves on when its date passes,
  when everyone on it is ticked Done, or when you press **✓ Mark Christmas done** (stored in
  Occasions → Closed for; **Reopen** undoes it). Birthdays go by each person's next birthday:
  one ticked Done (or past) is skipped, so the Birthday board comes back for the next birthday.

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · Notion IDs:
[docs/NOTION_SETUP.md](docs/NOTION_SETUP.md) · Setup & deploy:
[docs/SETUP_WIZARD.md](docs/SETUP_WIZARD.md) · UI approvals:
[docs/UI_APPROVAL_WORKFLOW.md](docs/UI_APPROVAL_WORKFLOW.md)
