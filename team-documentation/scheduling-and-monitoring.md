# Scheduling and Monitoring

How the ETL Lambda runs on its own with Eventbridge, and how to check what happened.

## Schedule

| Setting         | Value                                                                                                                               |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Rule            | `city-air-tracker-etl-daily` (EventBridge)                                                                                          |
| Target          | Lambda `city-air-tracker-etl`                                                                                                       |
| Schedule        | `cron(1 6 * * ? *)` = daily at 06:01 UTC (12:01 AM Central)                                                                         |
| Enrichment rule | `city-air-tracker-enrichment-daily` → enrichment Lambda, `cron(30 6 * * ? *)` = 06:30 UTC (12:30 AM Central), input `{"limit": 50}` |

**Why daily:** our insights are daily, so once a day is enough. Each run pulls only the new hours since the last run (incremental). It also keeps us in the free tier: one run uses about 3 GB for up to 6 minutes, and once a day is roughly 32,000 GB-seconds a month, well under Lambda's 400,000 free. Hourly runs would go over.

## Scheduled vs manual runs

The code does the same thing either way. The only differences:

- **Event:** a manual Test sends `{}`. EventBridge sends its own event. The handler ignores the event, so this doesn't change anything.
- **Retries:** scheduled runs are asynchronous, so if one fails, Lambda retries it up to 2 more times by default. Manual Test runs don't retry.
- **Who sees the result:** a manual Test shows the result in the console. A scheduled run only shows up in CloudWatch and `pipeline_runs`.

## Where to find logs

CloudWatch, Log groups, `/aws/lambda/city-air-tracker-etl`. Each run is its own log stream, named by date and time.

Shortcut: Lambda, Monitor, View CloudWatch logs.

### Healthy run

- Log starts with `Starting pipeline.` and ends with `Pipeline completed successfully.`
- `REPORT` line at the end shows the duration (a few minutes) with no error
- `pipeline_runs`: an `incremental` row (if there were new hours), then gold and insight rows, all `success`
- Alarm `city-air-tracker-etl-errors` stays OK / Insufficient data

### Failed run

- Log shows `Pipeline failed to complete.` with a traceback, or `Task timed out`
- `pipeline_runs`: a `failed` row with `error_message`, or a row stuck on `running` if the run was killed by a timeout
- Alarm `city-air-tracker-etl-errors` goes to **In alarm** within about 5 minutes

## Confirming it ran on its own

The first scheduled run (Dec 3, 06:01 UTC) showed up in CloudWatch with 0 errors and wrote `success` rows to `pipeline_runs` (79 incremental, 80 gold, 81 insight).

## Pause or remove the schedule

- **Pause:** EventBridge, Rules, `city-air-tracker-etl-daily`, Disable. Enable again to resume.
- **Remove:** same place, Delete. Or Lambda, Configuration, Triggers, select it, Remove.
