# AWS End-to-End Verification (DREAM-68)

Proof that the whole pipeline runs on AWS with no laptop involved, plus the steps to check it again yourself.

Covers DREAM-68, 77, 79, 81, 82 and 83.

Related docs (not repeated here):

- [deployment-and-configuration.md](./deployment-and-configuration.md): AWS setup, SSM secrets, deploying a new image
- [docker_ecr_push.md](./docker_ecr_push.md): building and pushing the image
- [scheduling-and-monitoring.md](./scheduling-and-monitoring.md): the schedule, logs, healthy vs failed runs
- [enrichment-lambda.md](./enrichment-lambda.md): the enrichment Lambda

## What runs on AWS

| Piece            | Name                          | Region           |
| ---------------- | ----------------------------- | ---------------- |
| EventBridge rule | `city-air-tracker-etl-daily`  | us-east-2 (Ohio) |
| ETL Lambda       | `city-air-tracker-etl`        | us-east-2 (Ohio) |
| CloudWatch alarm | `city-air-tracker-etl-errors` | us-east-2 (Ohio) |
| Database         | Supabase (team project)       |                  |

The rule fires daily at 06:01 UTC (12:01 AM Central). The Lambda pulls new hours, loads raw, builds gold, and writes daily insights. Every step logs a row in `pipeline_runs`.

## 1. Scheduled run with no laptop

**Check:**

- AWS console > EventBridge > Rules > `city-air-tracker-etl-daily` is **Enabled**
- Schedule is set to: `cron(1 6 * * ? *)`
- Target is set to Lambda: `city-air-tracker-etl`

**Evidence:**

- First scheduled run: Dec 3, 06:01 UTC. Showed up in CloudWatch with 0 errors.
- Dec 4 scheduled run: `pipeline_runs` 122 to 127 all `success` (incremental, gold, insight).

![alt text](image-2.png)
![alt text](image-1.png)

## 2. Data lands in raw, gold and `pipeline_runs`

| Table   | Before (Dec 4) | After (Dec 5) | Added |
| ------- | -------------- | ------------- | ----- |
| raw     | 312,342        | 313,134       | +792  |
| gold    | 312,366        | 313,158       | +792  |
| insight | 13,007         | 13,040        | +33   |

+792 = 33 cities × 24 hours, and +33 = one new day per city. Exactly one day of new data, no gaps or duplicates.

## 3. Second run creates no duplicates (DREAM-81)

The scheduled ETL was invoked twice on Dec 4, about a second apart. That gave us a real second run on the same data.

**Duplicate check:** total rows matched unique keys in every table.

| Table         | Rows    | Duplicates |
| ------------- | ------- | ---------- |
| raw           | 312,342 | 0          |
| gold          | 312,366 | 0          |
| daily_insight | 13,007  | 0          |

**Why no duplicates:** loads use upserts (`ON CONFLICT`) on PK {city, timestamp} (raw, gold tables) or PK {city, date} (insights table), so running twice updates rows instead of adding new ones.

**Cleanup done during this check:**

- Removed old `Washington DC` rows from gold and insights.
- Removed 5 gold-only cities left over from an earlier city list (New York City, Honolulu, Anchorage, Nashville, Missoula; 42,869 rows).

**Open item:** Mar 1 2026 (UTC) is missing from raw for 7 western cities (Fresno, Salt Lake City, Phoenix, Portland, Los Angeles, Seattle, Boise), likely an API or backfill gap. Gold still has 24 Salt Lake City rows for that day from an earlier run. Fix later by re-pulling that day for those cities.

## 4. Failure check (DREAM-82)

| What we broke   | city-air-tracker-etl                 |
| --------------- | ------------------------------------ |
| How             | Setting the lambda timeout to 10 sec |
| Error           | ![alt text](image-4.png)             |
| CloudWatch      | ![alt text](image-3.png)             |
| pipeline_runs   | ![alt text](image-5.png)             |
| Dashboard       | No change                            |
| Reconfiguration | set timeout back to 15 minutes       |
| Clean run       | ![alt text](image-6.png)             |

## 5. How to repeat this check (DREAM-83)

1. **Schedule:** AWS console, region us-east-2. EventBridge, Rules (event bus `default`), open `city-air-tracker-etl-daily`. Confirm it's Enabled and the cron is `cron(1 6 * * ? *)`.
2. **Before counts:** run the count query from section 2 in the Supabase SQL editor before 12:01 AM Central. Save the result.
3. **Wait for the scheduled run.** Don't click Test.
4. **Logs:** CloudWatch, Log groups, `/aws/lambda/city-air-tracker-etl`. Open the newest stream. It should start with `Starting pipeline.` and end with `Pipeline completed successfully.`
5. **After counts:** run the count query again. Raw and gold should go up (or stay the same if the API had no new hours).
6. **pipeline_runs:**
   ```sql
   select * from pipeline_runs order by run_id desc limit 10;
   ```
   The newest rows should be `success` with start and end times.
7. **Duplicates:** in Lambda, click Test on `city-air-tracker-etl` within the same clock hour, then check that total rows still match unique keys.
8. **Dashboard:** open the Streamlit app and confirm the newest day shows up.
9. **Failure check:** repeat section 4, then restore and confirm a clean run.
