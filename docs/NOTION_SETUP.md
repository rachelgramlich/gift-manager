# Notion setup — Gift Manager (v2 schema)

## Hub page

**[🎁 Gift Manager](https://app.notion.com/p/425eab9e05398143a195c4548b6b5aaa)**. Connect your
Streamlit integration here (⋯ → Connections) so it can see all four databases.

## Databases

| Database | Data source ID (`collection://…`) | Env var |
|----------|-----------------------------------|---------|
| **[GLM] Occasions** | `425eab9e-0539-8172-8236-000b1275bcb2` | `NOTION_OCCASIONS_DS_ID` |
| **[GLM] People** | `425eab9e-0539-8101-a2d1-000ba3fb9052` | `NOTION_PEOPLE_DS_ID` |
| **[GLM] Ideas** | `425eab9e-0539-817f-8101-000baaed4600` | `NOTION_IDEAS_DS_ID` |
| **[GLM] Archived gifts** | `425eab9e-0539-81c9-a510-000b99feab4f` | `NOTION_ARCHIVED_GIFTS_DS_ID` |

These IDs are built into the app as defaults, so only `NOTION_API_KEY` is required.
The older `OCCASIONS_DS_ID` / `PEOPLE_DS_ID` names are still accepted.

The v1 databases (**[GLH] Person Occasions**, **[GLH] Current Items**, **[GLH] Gifts Given**) are
no longer used by the app and can be deleted once you're sure nothing in them is needed.

## App integration

1. Create an internal integration at https://www.notion.so/my-integrations (Read, Update, Insert).
2. Connect it to the hub page.
3. Run `just wizard` (writes `.streamlit/secrets.toml`) or put `NOTION_API_KEY` in `.env`.
4. `just ui`

The app removes ideas by moving them to Notion's trash (recoverable for 30 days).
