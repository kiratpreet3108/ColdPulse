# ColdPulse — Implementation Status

*Current deployment checkpoint: 1 December 2026. Verify the AWS account and resource availability after starting each AWS Academy lab session.*

## 1. Current AWS deployment

| Component | Current status | Evidence |
|---|---|---|
| DynamoDB `ColdPulse_FridgeState` | Deployed | Table listed and API returned fridge records |
| DynamoDB `ColdPulse_Readings` | Deployed | Table listed and API returned readings |
| DynamoDB `ColdPulse_Incidents` | Deployed | Table listed and API returned incident records |
| SNS `ColdPulse-Temperature-Alerts` | Deployed | Topic created; breach Lambda returned `alertSent: true`; recipient email delivery not confirmed |
| Lambda ingestion | Active / Successful | `get-function-configuration` output |
| Lambda watchdog | Active / Successful | `get-function-configuration` output |
| Watchdog stale-alert path | Observed in a controlled test | `lastReadingTime` `17:56:54 UTC`; `staleAlertSentAt` `18:11:01 UTC` (about 14m07s later), consistent with the >10-minute threshold and 5-minute schedule |
| EventBridge watchdog schedule | Deployed | Terraform apply created five-minute rule and target |
| API Gateway HTTP API | Deployed | Read routes returned HTTP 200 |
| CloudFront OAC | Deployed | Terraform output |
| Private S3 dashboard bucket | Deployed | `head-bucket` successful |
| S3 Block Public Access | Enabled in all four fields | `get-public-access-block` output; bucket remains private |
| S3 ownership | BucketOwnerEnforced | `get-bucket-ownership-controls` output |
| S3 bucket policy | Configured | Policy grants CloudFront distribution read access; no public website access is required |
| CloudFront distribution | Deployed | Distribution `E2T5765J1O7L63` reported `Deployed`; S3 bucket is the origin; CloudFront dashboard URL opened |
| React + Vite dashboard | Built and published | Build completed, files uploaded to S3; CloudFront distribution reported `Deployed` and the CloudFront URL opened the dashboard |
| Daily JSON report | Verified | API returned HTTP 200 and sample-based report data |
| Daily CSV report | Verified | CSV export route/download exercised |

## 2. Current deployment identifiers

- AWS account: `891377315656`
- Region: `us-east-1`
- API base URL: `https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com`
- Dashboard URL: `https://d1zyvt9b5zjxe.cloudfront.net`
- CloudFront distribution ID: `E2T5765J1O7L63`
- Dashboard bucket: `coldpulse-dashboard-891377315656`

These values are specific to the current AWS Academy account and can change if resources are recreated or a different lab account is assigned.

## 3. Frontend status

The frontend is **implemented and deployed**, not merely planned.

The React + Vite application is in `dashboard/`. Its production build was generated in `dashboard/dist/`, uploaded to the private S3 bucket, and served through CloudFront. The CloudFront distribution was observed in the `Deployed` state with the S3 bucket as its origin, and the CloudFront URL `https://d1zyvt9b5zjxe.cloudfront.net` opened the dashboard. S3 Block Public Access is enabled in all four fields, ownership is `BucketOwnerEnforced`, and the bucket policy restricts object reads to the CloudFront distribution. The live dashboard was observed displaying API-backed fridge cards, summary metrics, a temperature history chart, daily compliance data, incident sections, recent readings, and demo controls.

The dashboard uses the current API endpoint listed above. The current application creates fridge state records when readings arrive with new fridge IDs; it does not have a separate fridge-registration form.

## 4. Implemented application behaviour

- Safe operating range: 2°C to 8°C.
- Sustained breach threshold: five minutes.
- Fridge statuses: HEALTHY, SPIKE_SUSPECT, BREACH, STALE.
- Incident statuses: OPEN, ACKNOWLEDGED, RESOLVED.
- Reading retention: 90-day TTL configured.
- Watchdog schedule: every five minutes.
- Stale threshold: more than ten minutes without a reading.
- Escalation threshold: more than 30 minutes unresolved.
- API routes for fridge state, readings, incidents, acknowledgement, resolution, and daily JSON/CSV reporting.
- React dashboard hosted using private S3 origin and CloudFront OAC.

## 5. Tests completed in the current lab

| Test | Recorded result |
|---|---|
| API `GET /fridges`, `GET /readings`, `GET /incidents` | HTTP 200 |
| API `GET /reports/daily` | HTTP 200; sample-based report returned |
| Single high reading | `SPIKE_SUSPECT`; no incident created at that point |
| Sustained high-temperature demonstration | `BREACH`; incident `OPEN` created |
| Initial SNS publish | Lambda response reported `alertSent: true` |
| Incident acknowledgement | Exercised through the dashboard/API |
| Recovery and automatic incident resolution | Exercised |
| Daily report CSV | Download/export exercised |
| Additional fridge IDs | Simulator created `FRIDGE-DASH-002` and `FRIDGE-DASH-003` records |
| Dashboard build and publish | Vite build succeeded; S3 sync completed; CloudFront invalidation requested |

The confirmed breach test used timestamped simulated readings to exercise the five-minute rule quickly. It should be described as a controlled demo simulation, not as a five-minute real-time wait. The watchdog stale test is separate: the observed `staleAlertSentAt` marker was approximately 14 minutes 7 seconds after `lastReadingTime`, consistent with the stale threshold plus the scheduled invocation cadence. This is evidence of the watchdog trigger, not proof of email receipt.

## 6. Remaining validation

- Low-temperature sustained breach and its notification.
- Stale-alert deduplication across repeated watchdog runs.
- Capture a complete fridge-state item showing the resulting `STALE` status alongside its timestamps, if that exact status field is needed in the final evidence set.
- Escalation after more than 30 minutes and escalation deduplication.
- SNS publish-failure retry path.
- Confirming delivery of email notifications in the rebuilt AWS account. `alertSent: true` and the watchdog timestamp marker establish that the publish path was triggered, not that the subscriber inbox received the email.
- Full browser verification of all three fridge cards after the additional fridge records were created.
- Rechecking resources after a subsequent AWS Academy lab restart.
- Larger multi-device/load testing and automated end-to-end test suite.

## 7. Proposal goals not implemented or not verified

| Proposal item | Current status |
|---|---|
| Scheduled EventBridge watchdog | Deployed every five minutes |
| Daily scheduled compliance Lambda | Not verified as deployed |
| Dedicated compliance DynamoDB table | Not present in the recorded table list |
| Continuous safe-time percentage | Not implemented; current report uses reading counts |
| Longest breach duration in daily report | Not implemented |
| MKT | Not implemented |
| SMS alert delivery | Not verified |
| Physical sensor hardware | Simulated readings only |
| 50-device load test | Not verified |
| Automated end-to-end test suite | Not completed |

## 8. AWS Academy S3 permission workaround

The AWS Academy role explicitly denied `s3:GetBucketObjectLockConfiguration` when Terraform attempted to manage the S3 bucket. The bucket was therefore kept outside Terraform state; Terraform manages the CloudFront distribution and OAC. The bucket itself remains private and has a CloudFront-scoped read policy.

The Terraform state backup was saved outside the repository. The S3 bucket was detached from Terraform state using `terraform state rm aws_s3_bucket.dashboard`; this did not delete the physical bucket.

