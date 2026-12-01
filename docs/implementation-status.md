# ColdPulse — Implementation Status

*Current rebuild checkpoint: 1 December 2026. Re-check AWS resources before relying on this snapshot.*

## 1. Rebuilt AWS resources

| Component | Current checkpoint | Evidence |
|---|---|---|
| DynamoDB `ColdPulse_FridgeState` | Created | Appears in `list-tables` |
| DynamoDB `ColdPulse_Readings` | Created | Appears in `list-tables` |
| DynamoDB `ColdPulse_Incidents` | Created | Appears in `list-tables` |
| SNS `ColdPulse-Temperature-Alerts` | Created | Terraform apply output |
| Lambda ingestion | Active / Successful | `get-function-configuration` output |
| Lambda watchdog | Active / Successful | `get-function-configuration` output |
| EventBridge schedule | Created | Terraform apply output |
| API Gateway HTTP API | Created | Terraform apply output |
| CloudFront OAC | Created | Terraform apply output |
| S3 dashboard bucket | Exists | `head-bucket` successful |
| S3 public access block | Enabled in all four fields | `get-public-access-block` output |
| S3 ownership | BucketOwnerEnforced | `get-bucket-ownership-controls` output |
| S3 bucket policy | Not present at checkpoint | `NoSuchBucketPolicy` returned |
| CloudFront distribution | Pending | First Terraform apply stopped before distribution |

## 2. AWS Academy permission issue and workaround

The first Terraform apply created most backend resources and the S3 bucket, then stopped because the Academy role explicitly denies `s3:GetBucketObjectLockConfiguration`. The bucket is physically present and secure, but Terraform recorded `aws_s3_bucket.dashboard` in state.

The repository's current `infra/frontend.tf` keeps the bucket outside Terraform and lets Terraform manage CloudFront. Before running the next plan, back up the state and detach only the bucket address with `terraform state rm aws_s3_bucket.dashboard`. This does not delete the S3 bucket. See [deployment and operations](deployment-and-operations.md).

## 3. Remaining work

- Detach the S3 bucket address from Terraform state after backing up the state.
- Review and apply a plan that adds the CloudFront distribution without destroying existing backend resources.
- Add a CloudFront-only S3 bucket policy (if the Academy role permits it) while keeping Block Public Access enabled.
- Build and upload the dashboard files to the bucket.
- Set the dashboard API URL to the new API Gateway endpoint and test the live UI.
- Confirm a new-account SNS email subscription.
- Run end-to-end normal, breach, recovery, acknowledgement, stale, and escalation tests.

## 4. Application behaviour

- Safe operating range: 2°C to 8°C.
- Sustained breach threshold: five minutes.
- Fridge statuses: HEALTHY, SPIKE_SUSPECT, BREACH, STALE.
- Incident statuses: OPEN, ACKNOWLEDGED, RESOLVED.
- Readings TTL: 90 days.
- Watchdog schedule: every five minutes.
- Stale threshold: more than ten minutes without a reading.
- Escalation threshold: more than 30 minutes unresolved.

## 5. Proposal goals not yet verified

| Proposal item | Current status |
|---|---|
| Scheduled watchdog | Deployed |
| Daily scheduled compliance Lambda | Not verified |
| Dedicated compliance table | Not present in recorded table list |
| Safe-time percentage | Not implemented in verified report; current report uses reading counts |
| Longest breach duration | Not implemented in verified report |
| MKT | Not implemented in verified report |
| SMS alert delivery | Not verified |
| Physical sensors | Simulated readings only |
| 50-device load test | Not verified |
| Automated end-to-end suite | Not completed |
