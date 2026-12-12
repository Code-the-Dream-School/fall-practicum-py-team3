# CloudWatch Alarm Documentation

## What the alarm watches

The `city-air-tracker-etl-errors` alarm monitors the AWS Lambda `Errors` metric in `us-east-2` (Ohio). 
It counts failed invocations for the function named `city-air-tracker-etl`.

## Threshold

The alarm enters the `ALARM` state when CloudWatch records one or more failed invocations in a single 
five-minute period.

## Who is notified

No one receives an automatic notification because no alarm action is configured. Team members can check
the alarm’s state and history under CloudWatch → Alarms → city-air-tracker-etl-errors.

# How to check a scheduled run

1. In US East (Ohio), open CloudWatch → Logs → Log Management → Log groups.
2. Select /aws/lambda/city-air-tracker-etl. Under Log streams, open the stream with activity around the scheduled run time.
3. In Filter events, search for "Incremental extraction and loading completed". Check that the timestamp matches the run you’re reviewing.

For the December 5 run, this line confirms that incremental extraction and loading completed successfully:
2026-12-05 06:01:53,031 INFO pipeline.load.load: Incremental extraction and loading completed

If the search returns no matches, clear the filter and read the events around the scheduled time. A missing success line alone leaves the outcome unconfirmed. If you find an explicit failure message, add its exact wording so teammates can search for it too.