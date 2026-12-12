# City Air Tracker

A batch data pipeline that compares air quality across U.S. cities and Census divisions. It collects hourly readings from the OpenWeather Air Pollution API, stores them in Supabase (Postgres), turns them into daily records with an AQI category and a one-sentence summary, and shows the results in a Streamlit dashboard. It started as a script on a laptop and now runs on AWS.

## What was built

```
OpenWeather API -> extract -> raw_air_quality -> gold_air_quality -> daily_insight (+ enrichment) -> dashboard
```

| Stage | What it does | Table |
|---|---|---|
| Extract | Calls the OpenWeather historical air pollution endpoint for each city in [`cities.yaml`](./services/pipeline/src/pipeline/cities.yaml), which covers the nine Census divisions | none |
| Load raw | Saves readings as the API returned them, one row per city per hour. Missing values stay NULL | `raw_air_quality` |
| Gold | Adds an AQI category, a score and a rolling 24-hour average AQI | `gold_air_quality` |
| Daily insight | Turns the hourly gold rows into one row per city per day | `daily_insight` |
| Enrichment | Writes a one-sentence summary for each day with an LLM. A template sentence is used if the reply is unusable | `daily_insight` |
| Run tracking | Records the status and row counts of each run | `pipeline_runs` |
| Dashboard | Shows the daily results. See the [dashboard readme](./services/pipeline/src/pipeline/dashboard/readme.md) | reads `daily_insight` |

Table columns and keys: [supabase/SCHEMA.md](./supabase/SCHEMA.md).

### Why it is built this way

- **Raw data is stored as columns, not as JSON.** The values stay unmodified, queries are simple, and storage is small.
- **Reruns are designed to be safe.** The data tables have primary keys, and enrichment only reads days that have no insight yet and saves with an upsert, so running it again does not repeat work or duplicate rows.
- **Scheduled runs are incremental.** Each run pulls only the new hours. A backfill mode loads history ([backfill and incremental](./supabase/backfill_and_incremental.md)).
- **Enrichment is a separate step with its own Lambda handler,** so loading and enrichment can run and fail independently, and so LLM cost is capped by a per-call limit.
- **A bad LLM reply does not break a run.** Records with missing data are skipped with a reason, an unusable reply falls back to a template sentence, and one failing record does not stop the others.

## Where it runs

| | Local | AWS |
|---|---|---|
| Code runs as | a Python process on your computer | a container image in ECR, run by Lambda |
| Settings come from | the `.env` file | SSM Parameter Store |
| Database | your own Supabase project | the team Supabase project |
| Logs | your terminal | CloudWatch Logs |

AWS pieces: an ECR repository for the image, the ETL Lambda `city-air-tracker-etl`, an EventBridge schedule `city-air-tracker-etl-daily`, and a CloudWatch alarm `city-air-tracker-etl-errors` on Lambda errors. The enrichment step has its own handler in the same image (`pipeline.aws.enrichment_handler.enrichment_handler`). Details: [deployment and configuration](./team-documentation/deployment-and-configuration.md), [pushing the image](./team-documentation/docker_ecr_push.md), [enrichment Lambda](./team-documentation/enrichment-lambda.md).

## Runtime settings

Values are never stored in the repository. Locally they live in `.env` (copy [`.env.example`](./.env.example)). On AWS they are loaded from SSM parameters under the `/city-air-tracker/dev/` prefix.

| Setting | What it is for | Local | AWS |
|---|---|---|---|
| `OPENWEATHER_API_KEY` | OpenWeather API access | `.env` | SSM (ETL Lambda) |
| `SUPABASE_URL` | Database URL | `.env` | SSM (both Lambdas) |
| `SUPABASE_KEY` | Database key. Server-side use only | `.env` | SSM (both Lambdas) |
| `OPENAI_API_KEY` | LLM access for enrichment | `.env` | SSM (enrichment Lambda) |
| `USE_SSM` | `true` makes a Lambda load the values above from SSM | not set | `true` |

Other configuration:

| Setting | Value |
|---|---|
| ETL Lambda memory and timeout | 3008 MB and 15 minutes (a full run takes about 6 minutes) |
| Enrichment `limit` (field in the Lambda event) | Records to enrich per call. Default 25, maximum 300 |
| City list | [`cities.yaml`](./services/pipeline/src/pipeline/cities.yaml) |

## Schedule

| What | When |
|---|---|
| ETL Lambda (extract, load, transform) | Daily at 06:01 UTC (`cron(1 6 * * ? *)`), incremental |
| Enrichment | Started by invoking the Lambda with an event such as `{"limit": 25}`. See the [enrichment Lambda doc](./team-documentation/enrichment-lambda.md) |

Why daily, how a scheduled run differs from a manual one, and how to pause the schedule: [scheduling and monitoring](./team-documentation/scheduling-and-monitoring.md).

## Run it locally

1. Follow [SETUP.md](./SETUP.md) to clone the repository and create the virtual environment.
2. Copy `.env.example` to `.env` and fill in your own values. Use your own Supabase project, not the team's.
3. Create the tables by applying the files in `supabase/migrations/` in order. See [supabase/README.md](./supabase/README.md).
4. Run the pipeline from the repository root: `python -m pipeline.orchestration.flow`
5. Check the code: `ruff check`, `ruff format` and `pytest` (from the repository root).

## Monitoring and runbook

- Step-by-step walkthrough, from triggering a run to viewing the result: [runbook](./team-documentation/runbook.md)
- Logs, a healthy run and a failed run, and the alarm: [scheduling and monitoring](./team-documentation/scheduling-and-monitoring.md) and [CloudWatch notes](./team-documentation/cloudwatch_notes.md)

## Repository map

| Path | What is there |
|---|---|
| `services/pipeline/src/pipeline/` | Pipeline code: extract, load, transform, enrichment, aws (Lambda handlers), dashboard, config |
| `services/pipeline/tests/` | Automated tests (mocked, no API key needed) |
| `supabase/` | Table definitions (`migrations/`) and schema docs |
| `Dockerfile` | Builds the Lambda image |
| `team-documentation/` | Deployment, scheduling, decisions, notes |
| `docs/` | Course reference docs and milestones |
| `.github/workflows/` | CI checks (lint and tests) |

## More documentation

- [Team decisions](./team-documentation/team-decisions.md) and [architecture](./team-documentation/architecture/README.md)
- [Data contracts](./team-documentation/data-contracts.md)
- [Shared vocabulary](./team-documentation/CONTEXT.md)
- [Team notes index](./team-documentation/toc.md) and [reference docs index](./docs/docs_toc.md)

## Known limits

- The CloudWatch alarm has no notification action. It only shows in the CloudWatch console.
- ECR image tags are immutable, so every deploy needs a new tag.
- Each enrichment call handles a limited number of records, so a large backlog needs repeated calls.