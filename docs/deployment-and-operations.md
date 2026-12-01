# ColdPulse — Deployment and Operations Guide

## 1. Environment

| Setting | Value |
|---|---|
| Cloud provider | AWS |
| Region | `us-east-1` |
| Environment | AWS Academy Learner Lab |
| Execution role | `LabRole` |
| Frontend | React + Vite |
| Hosting | Private S3 origin + CloudFront OAC |
| Infrastructure as Code | Terraform |

AWS Academy lab resources may be reset or removed when the lab expires or is reset. Preserve source code and keep Terraform state backups private.

## 2. Current account deployment snapshot

The rebuilt lab account is `891377315656`. Resource identifiers and endpoints are environment-specific.

| Resource | Name |
|---|---|
| Fridge state table | `ColdPulse_FridgeState` |
| Readings table | `ColdPulse_Readings` |
| Incidents table | `ColdPulse_Incidents` |
| Ingestion Lambda | `ColdPulse-Temperature-Ingestion` |
| Watchdog Lambda | `ColdPulse-Stale-Watchdog` |
| SNS topic | `ColdPulse-Temperature-Alerts` |
| EventBridge schedule | `ColdPulse-Watchdog-Schedule` |
| Dashboard bucket | `coldpulse-dashboard-891377315656` |
| API Gateway HTTP API | `ColdPulse-API` |

At the partial deployment checkpoint, DynamoDB, Lambda, SNS, API Gateway, EventBridge, the OAC, and the S3 bucket had been created. The Lambda functions reported Active / Successful. CloudFront distribution creation was still pending.

## 3. AWS Academy S3 permission workaround

The AWS Academy role explicitly denies `s3:GetBucketObjectLockConfiguration`. Terraform's `aws_s3_bucket` resource attempts this read after creating the bucket, so that resource fails even though the bucket exists.

The dashboard bucket is managed outside Terraform. The bucket was confirmed to exist, with all S3 Block Public Access controls enabled and `BucketOwnerEnforced` ownership. The bucket policy check returned `NoSuchBucketPolicy`, meaning no bucket policy had yet been attached.

The Terraform configuration therefore keeps the bucket outside Terraform and manages CloudFront separately. When recovering from the partial initial apply, first back up the Terraform state, then detach only the bucket address:

```bash
cd ~/ColdPulse/infra
terraform state pull > ~/coldpulse-state-before-s3-detach.json
chmod 600 ~/coldpulse-state-before-s3-detach.json
terraform state rm aws_s3_bucket.dashboard
```

This removes the bucket from Terraform state only; it does not delete the physical S3 bucket. Review the next plan before applying and confirm that no working backend resources are scheduled for destruction.

After CloudFront is created, attach a bucket policy allowing `s3:GetObject` only to the CloudFront service principal with the distribution ARN as `AWS:SourceArn`. Keep public access blocked.

## 4. Dashboard build and deployment

From the project root:

```bash
cd ~/ColdPulse/dashboard
npm install
VITE_API_URL="$(cd ../infra && terraform output -raw api_endpoint)" npm run build
```

Deploy the build to the existing private bucket:

```bash
aws s3 sync dist/ s3://coldpulse-dashboard-891377315656
```

After the CloudFront distribution exists and the private bucket policy has been applied, invalidate the distribution cache:

```bash
aws cloudfront create-invalidation \
  --distribution-id <CLOUDFRONT_DISTRIBUTION_ID> \
  --paths "/*"
```

Do not guess the distribution ID or domain. Read them from `terraform output` or the CloudFront console.

## 5. Backend checks

Check the current account and region before deployments:

```bash
aws sts get-caller-identity
aws dynamodb list-tables --region us-east-1
aws lambda list-functions --region us-east-1
```

The ingestion Lambda serves the reading API and dashboard read/report routes. The watchdog is invoked by EventBridge every five minutes.

## 6. Terraform precautions

The first apply partially created resources, then stopped when the provider read S3 Object Lock configuration. Terraform state contains the successful resources and the bucket address. Do not discard the state or re-run apply without first detaching the bucket resource as documented above.

Before apply:

```bash
cd ~/ColdPulse/infra
terraform fmt -recursive
terraform validate
terraform plan -out=coldpulse-reviewed.tfplan
```

Inspect the full plan. Never accept unexpected destroy/replacement actions. Do not run `terraform destroy` as a lab shutdown step.

## 7. SNS notifications

The SNS topic is `ColdPulse-Temperature-Alerts`. An email subscription was confirmed in the original lab, but the subscription in this new AWS account must be checked and confirmed separately.

## 8. Repository hygiene

Do not commit AWS credentials, session tokens, Terraform state, `.terraform/`, `node_modules/`, or build output. Keep state backups outside GitHub and protected.
