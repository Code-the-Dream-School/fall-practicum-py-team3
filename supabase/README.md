# Supabase

Table definitions live in `migrations/` as numbered `.sql` files, each with an `-- up` and a `-- down` section. The tables are described in [SCHEMA.md](./SCHEMA.md).

## Apply the migrations

Use **your own** Supabase project (or a local Postgres), never the team's.

1. Get the Postgres connection string from your project's settings (the Connect panel). If the direct connection does not work from your network, use the pooler connection string shown there.
2. Set it for your terminal session only. Do not commit it or put it in a file in this repository:

```sh
export DATABASE_URL="postgresql://..."
```

3. Apply every file in numeric order. This applies only the `-- up` part of each file and stops at the `-- down` line:

```sh
for f in supabase/migrations/*.sql; do
  echo "Applying $f"
  awk 'tolower($0) ~ /^--[ \t]*down/ {exit} {print}' "$f" | psql "$DATABASE_URL" -v ON_ERROR_STOP=1
done
```

This needs the `psql` command (the PostgreSQL client). Without it, open the Supabase SQL Editor, paste everything above the `-- down` line of each file, in order, and run it.

The files are safe to run again. Never run the `-- down` part unless you want to delete the table.

## Check the result

```sh
psql "$DATABASE_URL" -c "\dt"
```
You should see `pipeline_runs`, `raw_air_quality`, `gold_air_quality` and `daily_insight`.

## More

- [SCHEMA.md](./SCHEMA.md): tables, columns and keys
- [backfill_and_incremental.md](./backfill_and_incremental.md): loading history and new data