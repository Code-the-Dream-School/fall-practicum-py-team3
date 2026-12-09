# Cost-Teardown Check

## I.) AWS Resources Created and Whether They Are Still Needed

| AWS Resources | Current Status | Still Needed? |
| --- | --- | --- |
| city-air-tracker-etl <b>Lambda</b> | Exists | Yes |
| city-air-tracker-enrichment <b>Lambda</b> | Exists | Yes |
| <b>EventBridge</b> ETL schedule | Enabled | Not needed while project is inactive. Can be disabled after demo. |
| <b>EventBridge</b> enrichment schedule | Enabled | Not needed while project is inactive. Can be disabled after demo. |
| <b>ECR</b> repository: fall-practicum-py-team3 | Exists | Yes, keep image for future redeployment. |
| <b>IAM</b> role: CityAirTracker-Lambda-ExecutionRole | Exists | Yes, required by the Lambda functions. |
| <b>SSM</b> Parameter Store | Exists; 4 parameters. | Yes, required to provide deployment configuration and secrets. |
| <b>CloudWatch</b> alarm | 1 alarm | Recommended to keep if the deployment is restarted. |
| <b>AWS Budget</b> | $100 budget | Recommended to retain for cost monitoring. |

<b>Teardown decision:</b> No AWS resources have been deleted or paused. All resources will remain available until after the team presentation. After the presentation, the team can disable both EventBridge schedules to prevent automatic executions. Lambda functions and ECR image can be retained if future redeployment is planned.

## II.) AWS Budgets Alarm and Spending

| Item | Result |
| --- | --- |
| AWS Budget Limit | $100 |
| Spending Shown | $0.05 |
| Remaining Budget | $99.95 |
| Budget Health Status | Healthy |

The cost and usage breakdown for Dec 2026 displayed $0.00 for the listed services:
- AWS Glue
- AWS Key Management Services
- AWS Lambda
- Amazon SNS
- Amazon SQS
- Amazon S3
- Amazon CloudWatch
- Amazon EC2 Container Registry (ECR)

<b>Conclusion:</b>
- Nov 2026 cost: $0.04
- Dec 2026 cost currently: $0.05 (subject to change)

## III.) How to Recreate Deployment
The City Air Tracker deployment can be recreated using the team's existing deployment documentation:

1. <b>Docker and ECR</b>: Refer to docker_ecr_push.md for building the Docker image, authenticating with Amazon ECR, tagging the image, and pushing it to the repository.

2. <b>ETL Lambda deployment</b>: refer to deployment-and-configuration.md for configuring and deploying the ETL Lambda function, including environment variables and AWS Systems Manager Parameter Store configuration.

3. <b>Enrichment Lambda deployment</b>: Refer to enrichment-lambda.md for deploying and configuring separate enrichment Lambda function.

4. <b>Scheduling</b>: Refer to the scheduling-and-monitoring.md for recreating the EventBridge schedules that trigger the ETL and enrichment functions.

5. <b>Monitoring</b>: Refer to cloudwatch_notes.md for recreating CloudWatch monitoring and alarms.
