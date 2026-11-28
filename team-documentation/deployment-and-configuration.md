# Deployment and configuration

How the pipeline is deployed to AWS Lambda, and what a teammate needs to reproduce or change it.

# Deployment and configuration

How the ETL pipeline is deployed to AWS Lambda, and what a teammate needs to reproduce or change it.

## AWS resources

| Resource         | Name                                | What it does                                                            |
| ---------------- | ----------------------------------- | ----------------------------------------------------------------------- |
| ECR repository   | fall-practicum-py-team3             | Stores the Docker image of the pipeline                                 |
| Lambda function  | city-air-tracker-etl                | Runs extract, load, and transform from that image (no enrichment)       |
| IAM role         | CityAirTracker-Lambda-ExecutionRole | Lets the Lambda write logs and read its SSM parameters                  |
| SSM parameters   | `/city-air-tracker/dev/*`           | Stores the secrets the Lambda needs                                     |
| CloudWatch alarm | `<function-name>-errors`            | Goes into ALARM if the Lambda has 1 or more errors in a 5 minute period |

Region: `us-east-2` (Ohio).

## Permissions

The IAM role has only what the Lambda needs:

- `AWSLambdaBasicExecutionRole`: write logs to CloudWatch
- `CityAirTracker-SSM-ReadAccess`: `ssm:GetParameter` and `ssm:GetParameters` on `/city-air-tracker/*` only

## Configuration and secrets

Secrets live in SSM Parameter Store as SecureString:

| SSM parameter                               | Becomes env var       |
| ------------------------------------------- | --------------------- |
| `/city-air-tracker/dev/openweather-api-key` | `OPENWEATHER_API_KEY` |
| `/city-air-tracker/dev/supabase-url`        | `SUPABASE_URL`        |
| `/city-air-tracker/dev/supabase-key`        | `SUPABASE_KEY`        |

The OpenAI key is not needed here. Enrichment runs in its own Lambda.

Lambda settings:

| Setting  | Value                                          |
| -------- | ---------------------------------------------- |
| Env vars | `USE_SSM=true` (the only one, no secrets here) |
| Memory   | 3008 MB (account max)                          |
| Timeout  | 15 min (a full run takes about 6 min)          |

When `USE_SSM=true`, `pipeline/aws/ssm.py` loads the secrets from SSM before the pipeline starts.

Where secrets live:

- Local: `.env` at the repo root. Copy `.env.example` and fill it in. `USE_SSM` is not set, so SSM is skipped.
- Cloud: SSM Parameter Store. The `.env` file is not baked into the image (it is listed in `.dockerignore`).

Safe to commit: `.env.example` (placeholders only).
Never commit: `.env`, AWS access keys, or any real key or URL value.

## Local vs Cloud runs

|                    | Local                                                                                              | Cloud                              |
| ------------------ | -------------------------------------------------------------------------------------------------- | ---------------------------------- |
| How it runs        | `docker run -p 9000:8080 --env-file .env -e AWS_LAMBDA_FUNCTION_TIMEOUT=900 city-air-tracker:test` | AWS Lambda runs the image from ECR |
| How it starts      | `curl` a test event to `localhost:9000`                                                            | Test button in the Lambda console  |
| Settings come from | `.env` file                                                                                        | SSM Parameter Store                |
| Logs               | Terminal                                                                                           | CloudWatch Logs                    |

The local emulator times out after 5 minutes by default, so pass `AWS_LAMBDA_FUNCTION_TIMEOUT=900`.

## How to deploy

1. Build, tag, and push the image to ECR with a new tag (steps in `docker_ecr_push.md`).
2. In Lambda, open `city-air-tracker-etl`, go to Code, Image, Deploy new image, and pick the new tag.
3. Check the settings above (memory, timeout, `USE_SSM=true`).
4. Go to Test, set the event JSON to `{}`, and click Test. It should return `{"statusCode": 200, "body": "ok"}` in about 6 minutes.

## How to confirm it wrote to the database

In Supabase, open the `pipeline_runs` table. A good run adds a new row with `status = success`, a `started_at` matching when you ran it, and non-zero `rows_extracted` and `rows_loaded`.

## Known issues and open questions

- ECR tags are immutable. Every deploy needs a new tag (for example `gerardo-v5`).
- ECR login expires after 12 hours. Log in again if the push says the token expired.
- `run_mode`, `window_start`, and `window_end` are null in `pipeline_runs` for Lambda runs.
- The alarm has no notification action yet. It only shows in CloudWatch, Alarms.
- TODO: confirm the trigger type (one time run vs daily schedule).

## AWS resources

| Resource            | Name                     | What it does                                                            |
| ------------------- | ------------------------ | ----------------------------------------------------------------------- |
| ECR repository      | fall-practicum-py-team3  | Stores the Docker image of the pipeline                                 |
| Lambda function     | city-air-tracker-etl     | Runs the pipeline from that image                                       |
| EventBridge trigger | TODO                     | Starts the Lambda (one time run for deployment)                         |
| CloudWatch alarm    | `<function-name>-errors` | Goes into ALARM if the Lambda has 1 or more errors in a 5 minute period |

Region: `us-east-2` (Ohio).

## Configuration and secrets

The Lambda needs these environment variables. Set them in the Lambda console (Configuration, Environment variables).

| Variable              | What it is           |
| --------------------- | -------------------- |
| `OPENWEATHER_API_KEY` | OpenWeather API key  |
| `SUPABASE_URL`        | Supabase project URL |
| `SUPABASE_KEY`        | Supabase key         |
| `OPENAI_API_KEY`      | OpenAI API key       |

Where they live:

- Local: in a `.env` file at the repo root. Copy `.env.example` and fill it in.
- Cloud: in the Lambda environment variables. The `.env` file is not baked into the image (it is listed in `.dockerignore`).

Safe to commit: `.env.example` (placeholders only).
Never commit: `.env`, AWS access keys, or any real key or URL value.

## Local vs Cloud runs

|                    | Local                                                                      | Cloud                                                         |
| ------------------ | -------------------------------------------------------------------------- | ------------------------------------------------------------- |
| How it runs        | `docker run -p 9000:8080 city-air-tracker:test` (built in Lambda emulator) | AWS Lambda runs the image from ECR                            |
| How it starts      | `curl` a test event to `localhost:9000`                                    | EventBridge trigger, or the Test button in the Lambda console |
| Settings come from | `.env` file                                                                | Lambda environment variables                                  |
| Logs               | Terminal                                                                   | CloudWatch Logs                                               |

See `docker_ecr_push.md` for the build, local test, and push steps.

## How to deploy

1. Build the image from the repo root: `docker build -t city-air-tracker:test .`
2. Push it to ECR (steps in `docker_ecr_push.md`).
3. Create or update the Lambda function from the ECR image.
4. Set the environment variables above.
5. Add the trigger.
6. Create the alarm: run `cloudwatch.py` with the Lambda's real function name.

## Handler

The Dockerfile `CMD` tells Lambda which function to run, in the form `package.file.function`.
Handler: `pipeline.aws.lambda_handler.lambda_handler`
