# Terraform infrastructure

Terraform configuration captured from the ColdPulse AWS Academy project folder.

## Contents

- DynamoDB tables for fridge state, readings, and incidents.
- SNS topic for temperature alerts.
- Ingestion Lambda and API Gateway HTTP API.
- Scheduled watchdog Lambda and EventBridge rule.
- Private S3/CloudFront dashboard delivery.

## Prerequisites

- Terraform >= 1.5
- AWS CLI credentials for the target AWS Academy account/role
- AWS region `us-east-1`
- Existing bucket `coldpulse-dashboard-992382545159` (managed separately in the recorded deployment)

## Important: review before applying

This is the Terraform snapshot from the CloudShell archive, not a guaranteed exact representation of the final live AWS environment.

Known differences requiring reconciliation:
- `frontend.tf` allows only POST and OPTIONS in the API CORS block, while the dashboard invokes GET routes.
- `watchdog.tf` supplies FRIDGE_TABLE only, while `watchdog.py` reads FRIDGE_TABLE, INCIDENTS_TABLE, and SNS_TOPIC_ARN.
- The existing S3 bucket was managed separately and was removed from Terraform state during earlier work.

Inspect live resources and state before planning or applying. A Terraform plan that replaces existing AWS resources must not be applied without understanding its effect.

```bash
terraform init
terraform state list
terraform plan
```

Terraform state files, AWS credentials, session tokens, and the local `.terraform/` provider cache are deliberately not stored in this public repository.
