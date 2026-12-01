# ColdPulse — Deployment and Operations Guide

## 1. Current environment

| Setting | Value |
|---|---|
| Cloud provider | AWS |
| Region | `us-east-1` |
| Environment | AWS Academy Learner Lab |
| Execution role | `LabRole` |
| Frontend | React + Vite |
| Hosting | Private S3 origin + CloudFront OAC |
| Infrastructure as Code | Terraform |

The current deployed account is `891377315656`. Resource identifiers and URLs are environment-specific.

## 2. Current live endpoints and resources

| Resource | Current value |
|---|---|
| Dashboard | https://d1zyvt9b5zjxe.cloudfront.net |
| API Gateway base URL | `https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com` |
| CloudFront distribution | `E2T5765J1O7L63` |
| Dashboard bucket | `coldpulse-dashboard-891377315656` |
| Fridge state table | `ColdPulse_FridgeState` |
| Readings table | `ColdPulse_Readings` |
| Incidents table | `ColdPulse_Incidents` |
| Ingestion Lambda | `ColdPulse-Temperature-Ingestion` |
| Watchdog Lambda | `ColdPulse-Stale-Watchdog` |
| SNS topic | `ColdPulse-Temperature-Alerts` |
| EventBridge schedule | `ColdPulse-Watchdog-Schedule` |

The React dashboard has been built and published to the private S3 bucket. CloudFront serves it using an origin access control arrangement. The dashboard was opened successfully and its API-backed sections were observed.

## 3. AWS Academy S3 permission workaround

The AWS Academy role explicitly denies `s3:GetBucketObjectLockConfiguration`. The Terraform AWS provider attempted this read when managing the S3 bucket and the first apply failed at that resource.

The workaround used in this deployment:
- Create and configure the private S3 bucket using AWS CLI.
- Keep all four S3 Block Public Access controls enabled.
- Use `BucketOwnerEnforced` object ownership.
- Keep the bucket outside Terraform state.
- Let Terraform manage CloudFront and its OAC.
- Attach a bucket policy granting `s3:GetObject` to the CloudFront service principal only when the request's `AWS:SourceArn` matches the distribution ARN.

The bucket policy is now configured. Do not make the bucket public to troubleshoot a CloudFront issue.

The Terraform state backup was stored outside the repository. The bucket address was detached from state using `terraform state rm aws_s3_bucket.dashboard`; this operation did not delete the bucket.

## 4. Normal startup after a lab session ends

When starting the next session:

1. Start the AWS Academy Learner Lab and wait for the AWS indicator to turn green.
2. Use region `us-east-1`.
3. Open CloudShell.
4. If the project folder is present, run:

```bash
cd ~/ColdPulse
bash scripts/pre-demo-check.sh
```

5. If the project folder is absent, clone it:

```bash
git clone https://github.com/kiratpreet3108/ColdPulse.git
cd ~/ColdPulse
bash scripts/pre-demo-check.sh
```

The pre-demo script checks the expected account ID, DynamoDB tables, Lambda status, API Gateway, S3 bucket, CloudFront distribution, and read-only API routes. If the account ID differs from `891377315656` or resources are missing, stop and inspect before attempting any deployment.

For a normal presentation, do **not** rerun `terraform apply`, `npm install`, the dashboard build, S3 sync, or CloudFront invalidation when the resources and site are already available.

## 5. Dashboard build and publishing (only when the source changes)

The dashboard source is already implemented in `dashboard/`. A new production build is needed only after frontend source/configuration changes.

```bash
cd ~/ColdPulse/dashboard
npm install --include=optional --no-audit --no-fund
VITE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com" npm run build
```

Upload the generated files to the private bucket:

```bash
aws s3 sync dist/ s3://coldpulse-dashboard-891377315656/
```

Invalidate the CloudFront cache:

```bash
aws cloudfront create-invalidation \
  --distribution-id E2T5765J1O7L63 \
  --paths "/*"
```

Wait for the invalidation to complete, then hard-refresh the browser.

## 6. API smoke checks

```bash
API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com"
curl -i "$API_URL/fridges"
curl -i "$API_URL/readings"
curl -i "$API_URL/incidents"
curl -i "$API_URL/reports/daily"
```

The current ingestion route is `POST /`. The API also exposes incident acknowledgement/resolution and daily JSON/CSV report routes.

## 7. Simulator and demonstration

Use test fridge identifiers only. Examples:

```bash
cd ~/ColdPulse

COLDPULSE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/" \
python3 simulator/simulator.py --scenario multi-fridge

COLDPULSE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/" \
python3 simulator/simulator.py --scenario breach --fridge FRIDGE-DEMO-001
```

The breach simulation uses timestamped readings to exercise the five-minute sustained-breach condition quickly. It is for a controlled demonstration, not a substitute for real sensor cadence.

## 8. Terraform precautions

Terraform state is local to the CloudShell project in this setup. Keep state backups private and outside GitHub. Do not run `terraform destroy` as a lab shutdown step. Do not run `terraform apply` merely to start a presentation session.

If infrastructure changes are required, inspect the current account and state first, back up the state, run `terraform fmt`, `terraform validate`, and `terraform plan`, then review the plan for unexpected replacement or deletion actions before applying.

## 9. SNS notifications

The SNS topic is `ColdPulse-Temperature-Alerts`. A confirmed email subscription was observed in the original deployment. The current rebuilt account's incident Lambda returned `alertSent: true` during the breach simulation, confirming that the publish call succeeded; verify recipient email delivery separately if it will be shown in the presentation.

## 10. Repository hygiene

Do not commit AWS credentials, session tokens, Terraform state, `.terraform/`, `node_modules/`, private keys, or generated build output. Keep Terraform state backups private.
