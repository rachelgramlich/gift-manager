# Gift Manager — setup

**Repo:** https://github.com/rachelgramlich/gift-manager ·
**Notion hub:** https://app.notion.com/p/425eab9e05398143a195c4548b6b5aaa

## 1. Local tooling

```bash
brew install just uv   # if needed
just setup
just demo              # optional: sample data, confirms Streamlit works
```

## 2. Connect Notion

```bash
just wizard
```

The wizard opens Notion's integrations page and the hub page, asks for your integration secret
(hidden input, never pasted in chat), writes `.streamlit/secrets.toml`, and tests the connection.
Manual alternative: copy `secrets.toml.example` to `.streamlit/secrets.toml`, or set
`NOTION_API_KEY` in `.env`.

## 3. Fill in Notion

- **[GLM] People**: everyone you buy for. Set **Birthday**, tick their **Occasions**, and use
  **Sort order** for board order. Keep **Self** (`Is self`) for your own wish list. For a
  household gift, add a row with **Is group** and pick its **Members**.
- **[GLM] Occasions**: Birthday uses each person's birthday; fixed holidays use Month/Day.
  Movable feasts (Easter, Hanukkah) aren't supported yet.
- Ideas can be added in the app or in **[GLM] Ideas** (set **Gifts for**).

## 4. Run it

```bash
just ui   # http://127.0.0.1:8766
```

The **Setup** page in the app shows what's connected.

## 5. Streamlit Community Cloud (optional, household)

- https://share.streamlit.io → New app → repo `rachelgramlich/gift-manager`, branch `main`
- Main file: `src/gift_manager/ui/app.py` (the old `src/gift_list_hub/ui/app.py` path also works)
- Cloud installs from `requirements.txt`, which includes the app itself (`.`).
- Secrets: paste the contents of your `.streamlit/secrets.toml`.
- Google sign-in: set `REQUIRE_AUTH = true`, `AUTH_EMAIL_ALLOWLIST = "a@x.com,b@y.com"`, and
  fill the `[auth]` table (Google OAuth client; redirect URI
  `https://<your-app>.streamlit.app/oauth2callback`).
- Optional feedback box: `GITHUB_FEEDBACK_TOKEN` (fine-grained token with Issues: write on this
  repo). Submissions become GitHub issues labeled `feedback`.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| "Couldn't load from Notion" | Connect the integration to the hub page |
| Person missing from a board | Tick that occasion in their **Occasions** and make sure **Active** is on |
| Birthday card says "No date" | Set **Birthday** on People (groups never have one) |
| Bought gift vanished from the board | Its occasion passed; it's under that person's archived gifts on the Ideas page / **[GLM] Archived gifts** |
