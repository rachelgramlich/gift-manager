# Notion setup — Gift List Hub

Created **2026-11-27** in your workspace.

## Hub page

**[Gift Hub](https://app.notion.com/p/425eab9e05398143a195c4548b6b5aaa)**

## Databases

| Database | Data source ID (`collection://…`) |
|----------|-----------------------------------|
| **[GLH] Occasions** | `425eab9e-0539-8172-8236-000b1275bcb2` |
| **[GLH] People** | `425eab9e-0539-8101-a2d1-000ba3fb9052` |
| **[GLH] Person Occasions** | `425eab9e-0539-81bf-9531-000bdcabdb7d` |
| **[GLH] Current Items** | `425eab9e-0539-8171-8380-000b0e705a01` |
| **[GLH] Gifts Given** | `425eab9e-0539-8113-aabb-000b5feeb3cb` |

Seeded occasions: **Birthday** (`person_birthday`), **Christmas** (12/25), **Valentine's Day** (2/14).  
Seeded people: **Self** (`Is self` checked).

## App integration

1. Create a Notion internal integration.
2. On the hub page: **⋯ → Connections → Add** your integration.
3. Copy the secret → `NOTION_API_KEY` in `.env`.
4. Copy data source IDs from `.env.example` (or this doc).
5. `STORE=notion just ui`

Cursor’s Notion MCP is separate from your Streamlit integration token.