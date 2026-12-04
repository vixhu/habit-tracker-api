# Database migrations

Schema changes are numbered SQL files in this directory. Apply them to Cloudflare D1. Do not edit a migration after it has been applied.

```bash
npx wrangler d1 execute habit-tracker --remote --file=migrations/0002_indexes.sql
```

`0001_initial_schema.sql` created the business tables. `0002_indexes.sql` adds the uniqueness and lookup indexes. The Worker reads and writes those tables through the `DB` binding. There is no SQLAlchemy metadata and no Alembic history.
