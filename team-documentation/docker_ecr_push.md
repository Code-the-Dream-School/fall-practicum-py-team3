# Build and push the Docker image to ECR

This builds the pipeline as an AWS Lambda container image and pushes it to our ECR repo.

## One-time setup

1. Install and start Docker Desktop.
2. Install the AWS CLI (check with `aws --version`).
3. Create an access key (IAM, your user, Security credentials) and run `aws configure`. Use region `us-east-2` and output `json`. Never commit or share your keys.

## Build

From the repo root:

```
docker build -t city-air-tracker:test .
```

## Test locally first

The base image has a built in Lambda emulator, so you can test before pushing. Docker Desktop must be running. If you changed any code or the handler name, rerun the build step first.

1. Start the container. Leave this terminal open, it keeps running:

```
docker run -p 9000:8080 city-air-tracker:test
```

2. In a second terminal, send it a test event:

Windows (Powershell):

```
curl.exe -X POST "http://localhost:9000/2015-03-31/functions/function/invocations" -d "{}"
```

Mac or Linux:

```
curl -X POST "http://localhost:9000/2015-03-31/functions/function/invocations" -d "{}"
```

You should get back something like:

```
{"statusCode": 200, "body": "{\"message\": \"Hello from Lambda!\", \"received\": {}}"}
```

3. Stop the container with Ctrl+C in the first terminal. If you get a "port already in use" error next time, an old container is still running. Stop it in Docker Desktop.

## Push to ECR

Run from the repo root. Replace `<tag>` with a new tag every time
(for example `gerardo-v5`). ECR tags can't be reused.

1. Check which tags are taken:

```
aws ecr describe-images --repository-name fall-practicum-py-team3 --region us-east-2 --query "imageDetails[].imageTags"
```

2. Log in (expires after 12 hours):

```
aws ecr get-login-password --region us-east-2 | docker login --username AWS --password-stdin 375124020099.dkr.ecr.us-east-2.amazonaws.com
```

3. Build:

```
docker build --platform linux/amd64 --provenance=false -t fall-practicum-py-team3:<tag> .
```

4. Tag:

```
docker tag fall-practicum-py-team3:<tag> 375124020099.dkr.ecr.us-east-2.amazonaws.com/fall-practicum-py-team3:<tag>
```

5. Push:

```
docker push 375124020099.dkr.ecr.us-east-2.amazonaws.com/fall-practicum-py-team3:<tag>
```

## Deploy to Lambda

In each Lambda (ETL and enrichment): Code, Image, Deploy new image,
pick the new tag. Check that enrichment keeps its CMD override:
`pipeline.aws.enrichment_handler.enrichment_handler`
