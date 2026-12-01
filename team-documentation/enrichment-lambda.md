Enrichment Lambda
Adds the one-sentence LLM insight to daily_insight. It is a separate Lambda from the
ETL Lambda, so ingest and enrichment can run and fail independently.

Code: services/pipeline/src/pipeline/aws/enrichment_handler.py
Handler: pipeline.aws.enrichment_handler.enrichment_handler
Image: the same container image as the ETL Lambda (see docker_ecr_push.md). Only the
handler differs: the image's default is pipeline.aws.lambda_handler.lambda_handler, so
this Lambda overrides it in its image configuration (CMD override).
How it is triggered
Manually, by invoking the Lambda with a test event:

{"limit": 5}
limit is how many records to enrich in this call (a whole number, 1 or more).
If it is missing, the default is 25. The cap is 300 (set in enrichment_handler.py).
A schedule (EventBridge, DREAM-63) is planned. It must be created disabled and only
enabled after the cost is agreed, because every record is a paid LLM call.
How it decides which records to enrich
It reads rows in daily_insight where enriched_at is empty, ordered by city and
timestamp, and takes the first limit of them. Rows that already have an insight are
never read.

Idempotent behavior
Enriched rows are skipped, so running again never repeats LLM calls.
Results are saved with an upsert on (city, timestamp), so there are no duplicate rows.
A record that failed keeps an empty enriched_at and an enrichment_error, so the
next run tries it again.
To enrich everything, invoke it repeatedly. If processed equals limit, there may be
more. Do not loop automatically without a cost check.
Failures
A failure on one record does not stop the others. The record gets an error reason.
Records with missing or invalid data are not sent to the LLM.
An unusable LLM reply (empty, too long, more than one sentence, blocked words) is
replaced with a template sentence (insight_source = template).
If every record in a call fails, or a setting such as the OpenAI key is missing, the
Lambda raises an error, which shows up in CloudWatch and the alarm.
Response
{"statusCode": 200, "body": "{\"limit\": 5, \"processed\": 5, \"enriched\": 5, \"failed\": 0}"}
Counts only. Error text is written to the logs, not returned.

Settings
With USE_SSM=true, the handler loads these SSM parameters into environment variables
(see ENRICHMENT_PARAMS in pipeline/aws/ssm.py):

SSM parameter	Environment variable
/city-air-tracker/dev/supabase-url	SUPABASE_URL
/city-air-tracker/dev/supabase-key	SUPABASE_KEY
/city-air-tracker/dev/openai-api-key	OPENAI_API_KEY
The OpenAI parameter must exist in SSM, and the Lambda's role must be allowed to read
it, before the Lambda can run. Never put values in the code, the image, or this document.

Creating the Lambda
Read deployment-and-configuration.md and confirm the AWS safety rails first.

Create a Lambda from the container image already in ECR.
In its image configuration, set the CMD override to
pipeline.aws.enrichment_handler.enrichment_handler.
Set environment variable USE_SSM=true on the Lambda. Without it, the handler will
look for keys in local env vars instead of SSM and will fail.
Set the timeout above the time for one call. It was measured at about 1.2 seconds per
record, so a limit of 300 needs about 6 minutes, within Lambda's 15-minute max.
Give it the same role pattern as the ETL Lambda, with read access to the SSM
parameters listed above.
Test with {"limit": 1}, check the OpenAI usage, and only then raise the limit.
Delete any test resources you created.