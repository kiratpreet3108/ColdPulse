# ColdPulse — Deployment and Operations Guide

## 1. Environment used

The recorded deployment environment is:

| Setting | Value |
|---|---|
| Cloud provider | AWS |
| Region | `us-east-1` |
| Environment | AWS Academy lab |
| Execution role used by the lab | `LabRole` |
| Frontend | React + Vite |
| Hosting | Private S3 origin + CloudFront |
| Infrastructure as Code | Terraform |

AWS Academy accounts are lab environments. Resources can be reset or deleted when the lab is stopped, restarted, or expires, depending on the lab configuration. Preserve the source code and Terraform state safely before ending a lab session.

## 2. Deployed resource names

The following names were recorded during implementation:

| Resource | Name |
|---|---|
| Fridge state table | `ColdPulse_FridgeState` |
| Readings table | `ColdPulse_Readings` |
| Incidents table | `ColdPulse_Incidents` |
| Ingestion Lambda | `ColdPulse-Temperature-Ingestion` |
| Watchdog Lambda | `ColdPulse-Stale-Watchdog` |
| SNS topic | `ColdPulse-Temperature-Alerts` |
| EventBridge schedule | `ColdPulse-Watchdog-Schedule` |
| S3 bucket | `coldpulse-dashboard-992382545159` |
| API Gateway HTTP API | `ColdPulse-API` |

Resource IDs, endpoint URLs, CloudFront distribution IDs, and account identifiers are environment-specific and should be checked in AWS before each deployment. Do not assume an old CloudFront URL remains current after infrastructure changes.

## 3. Frontend build and deployment

The dashboard project was developed under `dashboard/` using Vite.

Typical local/CloudShell commands:

```bash
cd ~/coldpulse/dashboard
npm install
npm run build
```

The build output is normally written to `dist/`. Deploy it to the configured bucket only after verifying the target bucket:

```bash
aws s3 sync dist/ s3://<YOUR_DASHBOARD_BUCKET> --delete
```

After uploading, invalidate the CloudFront cache using the actual distribution ID from the AWS console or CLI:

```bash
aws cloudfront create-invalidation \
  --distribution-id <YOUR_CLOUDFRONT_DISTRIBUTION_ID> \
  --paths "/*"
```

Do not paste a guessed distribution ID or domain into commands. Confirm both from the live CloudFront distribution.

The Vite app needs the correct API base URL at build time if it uses an environment variable. Confirm the variable name in the dashboard source before setting it (a common Vite convention is a `VITE_` prefix, but the exact name is defined by the app).

## 4. Backend and API operations

The ingestion Lambda is responsible for both ingestion and the dashboard API routes. The watchdog Lambda is invoked by EventBridge every five minutes.

Before updating code:
1. Confirm the active AWS Academy lab session and selected region.
2. Confirm the current Lambda function names and API Gateway integration.
3. Keep a copy of the current source files.
4. Check the Lambda environment variables, especially DynamoDB table names and SNS topic ARN.
5. Run syntax checks and review the deployment package before uploading.
6. Invoke a harmless/read-only endpoint after deployment.

Do not assume an API Gateway ID or a Lambda ARN from an old session is still valid after lab cleanup/recreation.

## 5. Terraform precautions

Terraform was used for the infrastructure. During the implementation, the existing dashboard S3 bucket was removed from Terraform state management to avoid duplicate ownership while the bucket remained separately managed. The checked-in Terraform files are the CloudShell snapshot and do not fully reflect manual configuration changes made to the live lab: the API CORS block currently lists POST/OPTIONS although the app calls GET endpoints, and the watchdog Lambda block sets only FRIDGE_TABLE even though the code reads INCIDENTS_TABLE and SNS_TOPIC_ARN. Those values were configured separately during deployment. Do not blindly run `terraform apply`, import resources, or recreate the S3 bucket without reconciling the live resources, current state, and this configuration.

Recommended inspection sequence:

```bash
cd ~/coldpulse/infra
terraform version
terraform state list
terraform plan
```

Review the plan carefully. Confirm that it will not replace or delete resources unexpectedly before applying.

Back up the Terraform state files before any state operation:

```bash
cp terraform.tfstate ~/coldpulse-terraform.tfstate.backup
cp terraform.tfstate.backup ~/coldpulse-terraform.tfstate.previous.backup
```

Keep Terraform state private. It can contain sensitive infrastructure metadata and should not be committed to a public GitHub repository.

**Do not run `terraform destroy` as a routine shutdown step.** AWS Academy lab cleanup and Terraform resource deletion are different operations. Understand which resources will be removed before taking action.

## 6. S3 and CloudFront

The dashboard bucket was configured as private:
- S3 Block Public Access settings were enabled.
- Object ownership was configured with bucket-owner enforced ownership.
- CloudFront uses an origin access control arrangement to access S3.

Do not enable public bucket access to troubleshoot a CloudFront issue without first checking the OAC and bucket policy. The expected user-facing URL is the CloudFront domain, not the S3 bucket URL.

## 7. SNS email subscription

The SNS topic used by ColdPulse is `ColdPulse-Temperature-Alerts`. An email subscription was confirmed during implementation. A recipient must confirm the SNS subscription message before email notifications are delivered.

SMS delivery was described in the initial project concept but has not been verified in the current deployment record.

## 8. AWS Academy lab shutdown and restart

Before ending a lab:
- Save the project source files outside the temporary lab filesystem.
- Back up Terraform state securely.
- Record the deployed API base URL, CloudFront domain, and resource names for later inspection.
- Do not include credentials, session tokens, or private state in GitHub.

When restarting:
1. Start the AWS Academy lab and confirm the current role/credentials.
2. Set the CLI region to `us-east-1`.
3. Check whether the DynamoDB tables, Lambda functions, API Gateway, SNS topic, EventBridge rule, S3 bucket, and CloudFront distribution still exist.
4. Compare the live resources with Terraform state before applying any changes.
5. Rebuild/redeploy the dashboard if the S3 or CloudFront resources were removed.
6. Test the API and dashboard after restoration.

A CloudFront URL is only useful while the distribution and its origin resources continue to exist and are enabled. Do not promise permanent availability for an AWS Academy lab deployment.

## 9. Public repository hygiene

Before uploading project source:
- Exclude `.env`, AWS credentials, access keys, session tokens, private keys, and Terraform state.
- Exclude `.terraform/`, build caches, and `node_modules/`.
- Include a sanitized `.env.example` if configuration names are useful.
- Include source code, Terraform files, README, and documentation.
- Remove private phone numbers, email addresses, roll numbers, and other personal contact data from public docs unless every affected person has explicitly agreed to publish them.
