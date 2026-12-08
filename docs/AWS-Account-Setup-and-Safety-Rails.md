
City Air Tracker
AWS Account Setup and Safety Rails
Project: Code the Dream – Fall 2026
Team: Team 3
Sprint: Sprint 4 – AWS Setup and Deployment
Jira Ticket: DREAM-58
AWS Region: US East (Ohio) – us-east-2

1. Purpose
The purpose of this document is to explain how the AWS environment for the City Air Tracker project is configured, secured, and monitored.
The goal is to provide students with controlled access to AWS while protecting the project account from unauthorized access and unexpected cloud costs.
This document covers AWS account security, IAM access management, budget configuration, cost alerts, and student responsibilities.

2. Scope
The AWS setup supports the City Air Tracker project's scheduled data pipeline deployment.
The AWS infrastructure includes:
* AWS Lambda for executing the data pipeline.
* Amazon EventBridge for scheduled pipeline execution.
* Amazon CloudWatch for logging and monitoring.
* Amazon ECR for private container image storage where required by the deployment workflow.
* AWS Systems Manager Parameter Store for secure application configuration and secret management.
* AWS IAM for identity, access management, and permissions.
The Streamlit dashboard operates separately from the scheduled AWS pipeline.
Note: This document focuses on AWS account setup, security controls, and infrastructure preparation. Actual deployment and service implementation status are documented separately.

Identity and Access Management (IAM)
AWS Identity and Access Management (IAM) is used to manage access to AWS resources.
For the City Air Tracker project, individual IAM identities are used to provide controlled access to authorized team members.
The administrator manages user access and assigns permissions according to each member's responsibilities.
Security practices:
* Avoid sharing AWS credentials between team members.
* Use individual identities to improve accountability.
* Follow the principle of least privilege.
* Avoid granting administrator permissions unless necessary.
* Review access permissions periodically.
 IAM users configured for the project



 IAM Permissions and Access Control
After creating individual IAM users, permissions are assigned to control which AWS services and actions each user can access.
AWS IAM supports permission management through:
* AWS managed policies.
* Customer managed policies.
* Inline policies.
* IAM groups.
The project administrator is responsible for reviewing permissions and ensuring that each team member receives only the access required for their assigned tasks.
Principle of Least Privilege
Users should not automatically receive full administrator access. Permissions should be granted based on project responsibilities.
IAM user permissions.



Administrator IAM user permissions configured for AWS account management.




Root Account Security



The AWS root user is the original account owner and has full access to the AWS account. It is reserved for account-level activities and should not be used for routine project development or shared with students.
* Root account access is restricted to the authorized account owner.
* MFA is enabled on the root account to provide an additional layer of security.
* Root credentials must never be shared with students.
* Routine project administration is performed through designated IAM administrator accounts.

AWS Budget Alert Configuration


The project has four actual-cost alert thresholds configured for its $100 monthly AWS budget.
AlertSpending threshold25%$2550%$5075%$75100%$100All four thresholds were shown as Not exceeded during the November 19, 2026 review.
These alerts help the project administrator monitor spending at different levels and respond before costs exceed the monthly budget.
Important: AWS Budgets sends notifications when configured thresholds are exceeded. It does not automatically stop running resources.

IAM Groups and Student Access Management
To simplify access management, two primary IAM groups were created for the City Air Tracker project.
IAM GroupPurposeCityTracker-MentorsProvides access to authorized mentors responsible for managing and overseeing AWS resources.CityTracker-DevelopersProvides development-related permissions for student team members.
Individual IAM users were assigned to the appropriate groups based on their project responsibilities.
Managing permissions through IAM groups makes it easier to assign, update, and review access without configuring permissions individually for every user.
Security Benefits:
* Centralized permission management.
* Consistent access across team members.
* Easier permission updates.
* Improved security through role-based access.
* Supports the principle of least privilege.

IAM groups configured for the City Air Tracker project.





IAM Policies and Developer Permissions
AWS IAM policies define which actions users and groups are allowed to perform on AWS resources.
For the City Air Tracker project, permissions were assigned to the developer group to support student development and deployment activities.
The developer group was configured with a combination of AWS managed policies and custom policies.
The permissions included:
Policy / PermissionPurposePowerUserAccessProvides broad access to AWS services for development, subject to IAM restrictions.Developer ECR Push AccessAllows authorized developers to authenticate and push container images to the project ECR repository.CloudWatch ReadOnlyAccessAllows developers to view logs and monitoring information.IAMUserChangePasswordAllows IAM users to manage their own passwords.Lambda Read-Only AccessAllows developers to view Lambda functions and configurations.Lambda Execution Role PermissionsSupports authorized Lambda execution-role operations.PassRole PermissionsAllows authorized users to pass the designated execution role to supported AWS services.Developer IAM Policy CreationSupports permitted IAM policy-management activities for development work.Security Considerations:
* Permissions should be limited to project requirements.
* Students should not receive unrestricted administrator access.
* Custom policies should restrict access to the necessary resources and actions.
* IAM permissions should be reviewed whenever project responsibilities change.

Developer IAM group policies configured for the City Air Tracker project.




Amazon Elastic Container Registry (ECR)
Amazon Elastic Container Registry (ECR) is an AWS-managed container registry used to store and manage Docker container images.
For the City Air Tracker project, a private ECR repository was created to support container image storage.
Repository Configuration:
SettingConfigurationRepository namefall-practicum-py-team3Repository typePrivateImage tag mutabilityImmutableEncryptionAES-256AWS RegionUS East (Ohio) – us-east-2Purpose:
The ECR repository provides a centralized location for storing Docker images built for the project.
Authorized developers can push container images to the repository using their assigned IAM permissions.
Security Benefits:
* Private repository access restricts image visibility.
* Image tag immutability helps prevent existing image tags from being overwritten.
* AES-256 encryption protects stored images.
* IAM permissions control who can access and manage repository images.
Amazon ECR repository configuration.


City Air Tracker Docker images stored in Amazon ECR.




AWS Lambda Execution Role
An IAM execution role was created for the City Air Tracker project to allow AWS Lambda functions to access the AWS resources required during execution.
Role name: CityAirTracker-Lambda-ExecutionRole
An execution role provides temporary permissions to Lambda when a function runs. It avoids the need to store individual AWS user credentials inside the application.
Purpose of the execution role:
The role is intended to provide the permissions required for:
* Amazon CloudWatch – Writing Lambda execution logs.
* AWS Systems Manager Parameter Store – Retrieving authorized application configuration and secrets.
* Other AWS resources required by the pipeline, where applicable.
Security Benefits:
* Avoids hardcoding AWS credentials in application code.
* Provides controlled service-to-service access.
* Supports the principle of least privilege.
* Allows administrators to manage Lambda permissions centrally.
The execution role's attached policies should be reviewed to ensure that only the permissions required by the application are granted.
Detailed IAM Policy Configuration
The Lambda execution role contains the following two policies:
1. AWSLambdaBasicExecutionRole
This AWS-managed policy grants the following permissions:
* logs:CreateLogGroup
* logs:CreateLogStream
* logs:PutLogEvents
These permissions allow Lambda functions to create log groups, create log streams, and publish execution logs to Amazon CloudWatch Logs.
2. CityAirTracker-SSM-ReadAccess
A custom inline IAM policy was created with the following permissions:
* ssm:GetParameter
* ssm:GetParameters
The policy restricts access to the following AWS Systems Manager parameter resource path:
arn:aws:ssm:us-east-2:375124020099:parameter/city-air-tracker/*
This ensures that the Lambda execution role can retrieve parameters within the designated City Air Tracker parameter path.
Security Benefit: The custom policy limits parameter access to project-specific resources instead of granting unrestricted access to all Systems Manager parameters.
IAM policy JSON showing CloudWatch logging and restricted Parameter Store read permissions.




Section 8: AWS Systems Manager – Parameter Store
This section explains how the City Air Tracker project stores application configuration and sensitive values securely instead of hardcoding them in the source code.
8.1 Purpose
AWS Systems Manager Parameter Store is used to store application configuration and sensitive values, such as API keys and database credentials. Lambda functions can retrieve the required values during execution through the IAM execution role.
8.2 Project Parameters
The following parameters were created for the development environment:
Parameter namePurpose/city-air-tracker/dev/openweather-api-keyOpenWeather API access/city-air-tracker/dev/supabase-keySupabase authentication/city-air-tracker/dev/supabase-urlSupabase project URL/city-air-tracker/dev/openai-              api-key      AI enrichment API key/configuration
The sensitive values should not be displayed in the documentation or screenshots.
8.3 Security
* Sensitive values are stored as SecureString parameters.
* The Lambda execution role has permission to retrieve authorized parameters.
* Application secrets are kept out of the source code and GitHub repository.
* Access is controlled through IAM permissions.

City Air Tracker application parameters configured in AWS Systems Manager Parameter Store.




Section 9: Amazon CloudWatch – Logging and Monitoring
9.1 Purpose
The City Air Tracker Lambda execution role includes the AWS-managed AWSLambdaBasicExecutionRole policy. This policy grants Lambda permission to create log groups and streams and publish execution logs to Amazon CloudWatch Logs. These permissions support monitoring and troubleshooting when Lambda functions execute.

9.2 Lambda Logging
The City Air Tracker Lambda execution role includes the AWS-managed policy AWSLambdaBasicExecutionRole.
This policy allows Lambda to:
* logs:CreateLogGroup – Create a CloudWatch log group.
* logs:CreateLogStream – Create a log stream for function execution.
* logs:PutLogEvents – Send execution log messages to CloudWatch.
9.3 Benefits
* Helps identify Lambda execution errors.
* Provides visibility into pipeline execution.
* Supports debugging and troubleshooting.
* Helps mentors monitor application behavior


10. Security Best Practices and Student Responsibilities
The AWS environment was prepared to provide students with controlled access to the resources required for the City Air Tracker project.
All team members are expected to follow these security practices:
* Use only their individually assigned AWS IAM accounts.
* Never share AWS passwords or access keys.
* Never use the AWS root account for routine development activities.
* Do not store API keys, database credentials, or other secrets in GitHub repositories.
* Use AWS services only for assigned project activities.
* Avoid creating unnecessary AWS resources that may increase project costs.
* Follow the permissions assigned to their IAM groups.
* Inform the project administrator or mentors if they encounter access or security issues.
These practices help protect the AWS account, maintain accountability, and reduce the risk of unexpected costs.

11. Conclusion
The AWS account for the City Air Tracker project was configured with a focus on security, controlled access, and cost management.
Individual IAM users and groups were created to provide appropriate access to mentors and student developers. IAM policies help control access to AWS resources, while root account security and MFA help protect the account.
An AWS monthly budget of $100 was configured with spending alerts at 25%, 50%, 75%, and 100%. Supporting AWS resources, including Amazon ECR, the Lambda execution role, and Systems Manager Parameter Store, were also configured for project requirements.
This setup provides students with a controlled AWS environment in which they can work on the project while following security best practices and monitoring cloud costs.

