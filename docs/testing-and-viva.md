# ColdPulse — Testing Plan and Viva Notes

## 1. Smoke checks and completed core workflows

The following results have been observed in the current AWS Academy account:

| Check | Recorded result |
|---|---|
| API `GET /fridges`, `GET /readings`, `GET /incidents` | Returned HTTP 200 |
| Daily JSON report endpoint | Returned report data (HTTP 200) |
| Daily CSV report endpoint | CSV export/download exercised |
| Dashboard from CloudFront | Loaded successfully and displayed API-backed data |
| Dashboard controls | Exercised in browser |
| Normal reading | HEALTHY state observed |
| Single high reading | SPIKE_SUSPECT observed; no incident at that point |
| Sustained high-temperature demo | BREACH state and OPEN incident created |
| Initial SNS publish | Ingestion response reported `alertSent: true` |
| Incident acknowledgement | Exercised |
| Recovery / automatic resolution | Exercised |
| Multiple fridge IDs | Simulator created additional fridge-state records |
| Watchdog Lambda deployment | Reported Active / Successful |
| Watchdog stale-alert path | Observed: `lastReadingTime` was `17:56:54 UTC`; `staleAlertSentAt` was `18:11:01 UTC` (about 14m07s later) |

SNS publish success means the Lambda's SNS publish call succeeded; it is not, by itself, proof that a recipient inbox received the email. Similarly, the observed watchdog `staleAlertSentAt` marker is evidence that the stale-alert path was triggered, but recipient email delivery remains unverified.

## 2. Test matrix

Run any additional tests against controlled test fridge IDs. Record the timestamp, API response, resulting DynamoDB state, notification evidence, and dashboard result.

| Test | Procedure | Expected result | Current status |
|---|---|---|---|
| Normal temperature | Send readings between 2°C and 8°C | Fridge remains HEALTHY; readings are stored | Verified |
| Single out-of-range reading | Send one reading above 8°C | SPIKE_SUSPECT; no confirmed incident yet | Verified |
| Sustained high breach | Use the controlled breach scenario with two out-of-range timestamps at least five minutes apart | BREACH state, incident record, SNS publish | Verified in demo simulation |
| Low-temperature breach | Send readings below 2°C for at least five minutes | Sustained breach is detected | Not yet verified |
| Recovery | Return an incident fridge to the safe range | Fridge returns to HEALTHY; active incident is resolved | Verified |
| Acknowledge | Use the dashboard/API acknowledgement action | Incident status changes to ACKNOWLEDGED | Verified |
| Manual resolve | Use the dashboard/API resolve action | Incident status changes to RESOLVED | Exercised; recovery auto-resolution also verified |
| Daily report JSON | Request the selected report date | Date-scoped report response | Verified |
| CSV export | Download the daily CSV route | Valid CSV returned | Verified |
| Multiple fridges | Send readings for more than one fridge ID | Separate fridge-state records are created | Verified by simulator/API; recheck card count in browser |
| Stale fridge / watchdog trigger | Stop readings and allow the scheduled watchdog to execute | Stale marker is recorded after the stale threshold is crossed | Observed in a controlled test: `lastReadingTime` `17:56:54 UTC`; `staleAlertSentAt` `18:11:01 UTC` (14m07s later). Confirm the exact `STALE` status field in a full state-item export if required. |
| Stale-alert deduplication | Leave a fridge stale over multiple watchdog runs | One stale alert for that stale period | Not yet verified |
| Incident escalation | Leave OPEN/ACKNOWLEDGED unresolved beyond 30 minutes | Escalation marker and notification | Not yet timed/verified |
| Escalation deduplication | Allow additional watchdog runs after escalation | No repeated escalation for the same incident | Not yet verified |
| SNS retry | Safely simulate/inspect a failed publish path | Marker released so a later run can retry | Not yet verified |
| New-account email delivery | Confirm subscription and observe recipient inbox | Alert email received | Verify separately |
| Lab restart | Restart lab and run the pre-demo check | Same resources/account available or missing items identified | Recheck on next session |

### Important note on the sustained-breach demo

The controlled simulator/dashboard breach scenario uses timestamped test readings to exercise the five-minute rule quickly. It is a presentation simulation; it does not wait five real minutes and should not be described as a live physical-sensor trial.

## 3. Evidence to capture

For the project demonstration, useful evidence includes:

1. Dashboard showing the live fridge cards and status summary.
2. Normal reading and its API response.
3. Single spike showing `SPIKE_SUSPECT` without a confirmed incident.
4. Sustained breach showing `BREACH` and the `OPEN` incident.
5. SNS publish response and, separately, a received email if available.
6. Acknowledgement and resolution actions.
7. Daily JSON report and downloaded CSV.
8. Multiple fridge records/cards.
9. Watchdog state-item evidence showing `lastReadingTime` and `staleAlertSentAt`, with the UTC timestamps visible.
10. EventBridge schedule and Watchdog Lambda logs/configuration for the stale and escalation thresholds.
11. CloudFront URL in the browser address bar, distribution status `Deployed`, and S3 origin/OAC evidence.
12. S3 Block Public Access and bucket policy evidence (mask account IDs/bucket identifiers before public sharing if desired).

Where possible, pair a dashboard screenshot with the corresponding API response or DynamoDB record.

## 4. Known technical limitations to explain honestly

- The report compliance percentage is based on sampled readings, not elapsed time.
- The report scan is currently bounded to 500 records.
- MKT and longest breach are described in the proposal but are not present in the verified report implementation.
- A separate daily scheduled compliance computation is not confirmed as deployed; the current report is generated through API requests.
- The stale-alert trigger has been observed through the `staleAlertSentAt` state marker. Stale-alert deduplication, greater-than-30-minute escalation, escalation deduplication, SNS failure/retry, and low-temperature breach still require separate timed/failure-path testing.
- The deployment uses an AWS Academy lab environment and may not remain available after a lab reset or resource cleanup.
- The API currently uses wildcard CORS and has no verified user authentication layer.
- The application uses simulated sensor data and is not a validated clinical monitoring product.

## 5. Viva questions and suggested answers

### Why use AWS Lambda instead of a continuously running server?

The workload is event-driven. A Lambda function runs when a reading arrives or when EventBridge triggers the watchdog, without maintaining a server process between events. This suits variable or bursty sensor reporting.

### Why use DynamoDB?

The application needs quick reads and writes for device state, readings, and incidents. DynamoDB is a managed NoSQL database and integrates directly with Lambda. It avoids managing database servers. Table access patterns and key schema should be matched to actual queries as the dataset grows.

### Why use API Gateway?

It exposes HTTPS routes to receive sensor readings and to serve data requested by the React dashboard. API Gateway invokes the backend Lambda without a separately hosted API server.

### Why use EventBridge in addition to reading-triggered Lambda?

A reading-triggered function cannot detect that a device has stopped sending readings, because no new request arrives. EventBridge invokes the watchdog on a schedule so silence can be detected. The watchdog also checks whether unresolved incidents have passed the escalation threshold.

### How does ColdPulse distinguish a spike from a confirmed incident?

A single out-of-range sample is marked SPIKE_SUSPECT. The backend records the start time and waits for another out-of-range reading. When a subsequent reading shows that the out-of-range period has reached the configured five-minute threshold, the fridge is marked BREACH and an OPEN incident is created. The demonstration uses timestamped simulated readings to exercise that threshold quickly.

### How are duplicate alerts reduced?

The application stores alert markers and uses conditional DynamoDB updates so only one invocation claims the initial/stale/escalation notification state. This reduces duplicate notifications caused by concurrent invocations or retries. It is not an absolute exactly-once guarantee across DynamoDB and SNS.

### What happens if a fridge stops reporting?

The watchdog compares `lastReadingTime` with the current time. After more than ten minutes without a reading, it marks the fridge STALE and attempts to notify subscribers. A controlled test recorded `lastReadingTime` at `17:56:54 UTC` and `staleAlertSentAt` at `18:11:01 UTC`, an interval of about 14 minutes 7 seconds, consistent with the threshold and five-minute schedule. The stale-alert trigger was therefore observed; duplicate suppression across later runs and delivery to the recipient inbox still need separate verification.

### What happens when a breach remains unresolved?

The watchdog checks OPEN and ACKNOWLEDGED incidents. When an incident is older than 30 minutes and has not been escalated, it records an escalation marker and attempts to publish an escalation alert. This timed escalation path remains to be validated.

### What is the difference between a fridge status and an incident status?

Fridge status describes the current operational state of a device (HEALTHY, SPIKE_SUSPECT, BREACH, STALE). Incident status describes the response workflow for a confirmed event (OPEN, ACKNOWLEDGED, RESOLVED).

### Why S3 and CloudFront for the dashboard?

The React application builds into static files. S3 stores those files, while CloudFront provides the browser-facing delivery layer. In the current deployment, the CloudFront distribution was observed as `Deployed`, the S3 bucket was its origin, and `https://d1zyvt9b5zjxe.cloudfront.net` opened the dashboard. The bucket remains private: all four S3 Block Public Access settings are enabled, ownership is `BucketOwnerEnforced`, and its policy grants object reads to the CloudFront distribution through origin access control.

### What does Terraform provide?

Terraform describes infrastructure in configuration files so resources can be inspected and provisioned in a repeatable way. In this project, S3 bucket management is kept outside Terraform because the AWS Academy role explicitly denies an Object Lock configuration read required by the provider.

### What are the current limitations of the daily report?

It calculates count-based compliance using the readings included in its bounded scan. It does not calculate continuous safe-time percentage, MKT, or longest breach duration. A separate scheduled daily aggregation job is also not verified as deployed.

### Is ColdPulse ready for actual vaccine storage operations?

No. It is an academic prototype using simulated input. Real use would require calibrated hardware, network/power resilience, authentication, security review, validated alert handling, auditability, appropriate operational procedures, and relevant regulatory/quality validation.

## 6. Suggested live demonstration sequence

1. Open the deployed CloudFront dashboard.
2. Show the fridge list and safe temperature range.
3. Trigger a normal reading.
4. Trigger a single spike and show SPIKE_SUSPECT without a confirmed incident.
5. Trigger the sustained-breach demo and show BREACH plus the OPEN incident.
6. Acknowledge the incident through the dashboard.
7. Send a recovery reading and show the resolved incident history.
8. Show the daily report and export the CSV.
9. Show multiple fridge cards/records.
10. Explain stale detection and escalation using the watchdog configuration; demonstrate those timed scenarios only if they have been prepared in advance.

Avoid waiting 30 minutes during a short viva unless escalation has been prepared in advance. Do not silently alter production thresholds without recording the change.
