# Terraform infrastructure

Terraform configuration for ColdPulse in the AWS Academy lab.

## S3 bucket management in AWS Academy

The AWS Academy role used for this deployment explicitly denies the `s3:GetBucketObjectLockConfiguration` permission required by the Terraform AWS provider's `aws_s3_bucket` read. The dashboard bucket is therefore **managed outside Terraform**. Terraform manages the CloudFront distribution and OAC, but does not create/read/delete the bucket.

The bucket `coldpulse-dashboard-891377315656` already exists in the current account. Its public access block is enabled and ownership is `BucketOwnerEnforced`. Do not recreate or delete it.

## Safe recovery after the partial first apply

The initial apply created the bucket and recorded it in Terraform state before failing on the denied Object Lock read. The current configuration no longer declares `aws_s3_bucket.dashboard`. Back up state, then detach only that bucket object from the Terraform state (this does **not** delete the bucket):

```bash
cd ~/ColdPulse/infra
terraform state pull > ~/coldpulse-state-before-s3-detach.json
chmod 600 ~/coldpulse-state-before-s3-detach.json
terraform state rm aws_s3_bucket.dashboard
```

Check the refreshed plan:

```bash
terraform fmt -recursive
terraform validate
terraform plan -out=coldpulse-after-s3-detach.tfplan
```

The plan must not propose destroying any existing DynamoDB, Lambda, API Gateway, SNS, EventBridge, or OAC resources. It should create the CloudFront distribution and any pending configuration updates. Review the full plan before applying.

## CloudFront and bucket policy

After CloudFront is created, get its distribution ARN/ID from Terraform outputs. Then add a bucket policy that allows only that CloudFront distribution (service principal, `s3:GetObject`, source ARN condition). Do not make the S3 bucket public.

The bucket currently has no bucket policy. The correct CloudFront-only policy is required before the distribution can read dashboard files.

## Other notes

- Terraform state is local. Keep the backup private and never commit it.
- Do not run `terraform destroy` as a routine lab shutdown step.
- Do not commit AWS credentials, session tokens, `.terraform/`, or Terraform state.
- If AWS Academy replaces the account, inspect resources and state before continuing.
