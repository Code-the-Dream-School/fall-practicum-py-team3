# From Local to Cloud: How City Air Tracker Moved to AWS

How our pipeline went from running on a laptop at the end of Sprint 3 to running on its own in AWS.

## 1. The pipeline at the end of Sprint 3 vs now

### End of Sprint 3 (local)

- One Prefect flow (`orchestration/flow.py`) ran every stage in order: extract, load raw, build gold and daily insights, then LLM enrichment.
- Each step was a Prefect task with its own retries (2 tries, short delay).
- It ran on a teammate's laptop. Secrets came from a local `.env` file.
- Extract did a full backfill every time: about a year of history per city, pulled in yearly chunks.
- The Streamlit dashboard also ran locally and read from Supabase.
- Nothing ran unless someone invoked a run in their computer.

### 2. Now (cloud)

| Piece               | What it does                                                             |
| ------------------- | ------------------------------------------------------------------------ |
| Docker image in ECR | One image holds all the pipeline code in `service/pipeline/src/#         |
| ETL Lambda          | `city-air-tracker-etl`: extract, load raw, build gold and daily insights |
| Enrichment Lambda   | `city-air-tracker-enrichment`: adds the LLM insight, runs on its own     |
| EventBridge rules   | Start the ETL at 06:01 UTC and enrichment at 06:30 UTC, every day        |
| SSM Parameter Store | Holds the API keys and Supabase settings                                 |
| CloudWatch          | Logs every run, and an alarm goes off on errors                          |
| Supabase            | Same database as before: raw, gold, daily insights, `pipeline_runs`      |

- Once we had our lambda uploaded to the cloud (AWS), we were able to test the ETL and Enrichment code by hitting test on each lambda individually.

- Each run pulls only the hours since the last successful run (incremental). On each run, the ETL Lambda checks pipeline_runs for the last successful backfill or incremental run. If there isn't one (a fresh database), it runs a full backfill first. After that, every run is incremental and only pulls the hours since the last successful run.

- No laptop is involved. Proof is in [aws-e2e-verification.md](./aws-e2e-verification.md).

## 3. Surprises and what went wrong

- I was surprised that there are templates that you can use. We expected to write the Dockerfile from scratch. Instead, `docker init` generated a starter Dockerfile and `.dockerignore`, and AWS provides a Lambda base image (`public.ecr.aws/lambda/python:3.12`) with the runtime and a local test emulator built in. Our final Dockerfile is about 10 lines: copy the code, `pip install`, and point to the handler. The dockerfile needed some configurations before I could get it to work properly but It was an easy fix.

- The console makes it easy to find and start services like Lambda, ECR and EventBridge. Finding where a specific setting lives was harder. For example, the Lambda timeout is under Configuration, General configuration, and our EventBridge rule is listed under "Scheduled rules (legacy)", not Event buses or Schedules. Being in the wrong region (we use us-east-2) also makes resources look like they're missing. After working with it for a few days, it gets a lot less confusing.

## 4. Cost and staying inside free limits

As of December 9, the AWS Billing dashboard shows our costs as $0.00 for most services, because the real charges are fractions of a cent and get rounded. AWS's cost analyzer gives the exact numbers:

**Total spend so far (Dec 1–9, 2026): about $0.075**

| Service                                                     | Charge     |
| ----------------------------------------------------------- | ---------- |
| Amazon ECR                                                  | ~$0.0754   |
| Amazon S3                                                   | ~$0.000015 |
| All others (Glue, KMS, Lambda, X-Ray, SNS, SQS, CloudWatch) | $0.00      |

**Is this within the free tier?** Almost:

- **Lambda, EventBridge, CloudWatch:** $0. We run once a day, at roughly 32,000 GB-seconds a month, well under Lambda's free 400,000.
- **ECR:** the only real cost. The free tier covers 500 MB a month of image storage. Each pushed image tag adds to storage, so we're slightly over and pay $0.10 per extra GB a month. Deleting old image tags would bring this back to $0.
- **S3:** a tiny overage, likely from request counts.

**Projected December total:** about $0.23 at the current rate.

**Not on AWS:** Supabase is on the free plan. The enrichment step makes about 33 OpenAI calls a day, a few cents a month.

See [cost-teardown-check.md](./cost-teardown-check.md) for the budget alarm and teardown plan.

## 5. What the project can do today, and what's left

### What works today

- **Runs on its own every day.** EventBridge starts the ETL Lambda at 06:01 UTC and the enrichment Lambda at 06:30 UTC. No laptop involved.
- **33 cities, Oct 2025 to today.** Hourly air quality from OpenWeather in raw, cleaned in gold, and summed up per day in `daily_insight`.
- **Starts itself from scratch.** On an empty database, the first run does a full backfill. After that, every run is incremental.
- **Safe to rerun.** All loads are upserts, so running twice doesn't create duplicates (see [aws-e2e-verification.md](./aws-e2e-verification.md)).
- **LLM insights.** Each city gets a one-sentence air quality summary per day, with a template fallback if the LLM's answer is unusable.
- **Tracked and monitored.** Every step writes to `pipeline_runs`, every run logs to CloudWatch, and an alarm goes off on errors.
- **Live dashboard** at https://airtracker.streamlit.app, showing daily AQI, categories and the insight for each city.

### Unfinished

- **Forecasting.** We planned an ML piece to predict tomorrow's AQI, but it wasn't built.
- **Missing-hour check.** Extract doesn't notice when the API leaves out hours, so gaps load silently. Example: Mar 1 2026 is missing for 7 western cities.
- **Killed runs.** A run stopped by a timeout leaves a `running` row in `pipeline_runs` instead of `failed`.

### Out of scope

- Using a deeper history due to lack of free storage.
