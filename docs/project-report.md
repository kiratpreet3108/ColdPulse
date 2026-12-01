# ColdPulse — Comprehensive Project Report

*An informal, detailed reading document for the project team*

## 1. What ColdPulse is

ColdPulse is a cloud-based monitoring and incident-response prototype for temperature-sensitive products such as vaccines. Refrigerators and transport containers used for vaccine storage must be maintained within a controlled temperature range. The project uses **2°C to 8°C** as its operating range.

The system processes temperature readings as they arrive. It keeps the latest known state of each fridge, stores readings for later review, detects sustained out-of-range conditions, and notifies staff. It also checks for devices that stop reporting, because a silent sensor or disconnected refrigerator can be as important as a high or low temperature.

ColdPulse is built around AWS managed/serverless services so compute and storage can respond to incoming events without maintaining a continuously running application server.

## 2. The problem being addressed

A cold-chain team needs more than the current temperature on a display. It needs a usable record of what happened and a way to distinguish a temporary disturbance from a sustained problem.

The project demonstrates responses to delayed detection, short-lived spikes, silent devices, incident follow-up, and operational reporting. It does not itself provide physical sensors, sensor calibration, power backup, or network redundancy.

## 3. Project goals and operating rules

| Area | Current project rule |
|---|---|
| Normal temperature band | 2°C to 8°C inclusive |
| Sustained excursion threshold | 5 minutes |
| Stale-device threshold | More than 10 minutes without a reading |
| Incident escalation threshold | More than 30 minutes unresolved |
| Watchdog schedule | Every 5 minutes |
| Reading retention | 90-day TTL configured for readings |
| Fridge statuses | HEALTHY, SPIKE_SUSPECT, BREACH, STALE |
| Incident statuses | OPEN, ACKNOWLEDGED, RESOLVED |

These thresholds are implementation settings for this prototype. They are not presented as a universal clinical or regulatory policy.

## 4. How a reading moves through the system

A simulated refrigerator sends a JSON payload containing a fridge identifier, temperature, and timestamp to API Gateway. API Gateway forwards the request to the ingestion Lambda.

The ingestion function validates the incoming data, records the reading, and updates the latest known state for the fridge. It compares the temperature with the configured 2–8°C range and uses previous state and timestamps to decide whether an out-of-range condition is still a temporary suspicion or has lasted long enough to become a confirmed breach.

A confirmed sustained breach creates an incident record and triggers an SNS notification. The system uses state markers/conditional updates to reduce duplicate notifications on retries. A safe reading can move the fridge back to a healthy state and the ingestion logic can automatically resolve an active incident after recovery.

The deployed React dashboard reads the API endpoints and displays fridge state, historical readings, incidents, and daily summaries.

## 5. AWS services and their roles

| Service | Role in ColdPulse |
|---|---|
| Amazon API Gateway (HTTP API) | HTTPS entry point for telemetry and dashboard API requests |
| AWS Lambda — ingestion | Validates readings, stores telemetry, maintains fridge state, creates/resolves incidents, and serves API routes |
| Amazon DynamoDB | Stores fridge state, historical readings, and incident records |
| Amazon SNS | Sends notifications to configured subscribers |
| Amazon EventBridge | Invokes the watchdog on a five-minute schedule |
| AWS Lambda — watchdog | Checks for stale fridges and escalates unresolved incidents |
| Amazon S3 | Stores the built static dashboard files; bucket is private |
| Amazon CloudFront | Serves the dashboard using origin access control rather than public S3 access |
| Terraform | Defines/manages infrastructure resources where AWS Academy permissions allow |
| CloudWatch | AWS service logs and operational diagnostics |
| React + Vite | Implemented and deployed browser-based dashboard |
| Python | Backend Lambda implementation and sensor simulation tooling |

## 6. Data storage at a high level

ColdPulse uses three DynamoDB tables:

### 6.1 `ColdPulse_FridgeState`

Stores the latest known state of each fridge, including current temperature, last-seen timestamp, status, breach tracking information, and active incident references/notification markers.

### 6.2 `ColdPulse_Readings`

Stores individual temperature readings for history and reporting. A 90-day TTL is configured so old readings can expire automatically. TTL deletion in DynamoDB is asynchronous; it should not be treated as an exact deletion deadline.

### 6.3 `ColdPulse_Incidents`

Stores confirmed incidents and their lifecycle state. The application supports OPEN, ACKNOWLEDGED, and RESOLVED statuses. Acknowledgement and resolution actions are exposed through the API.

The exact deployed key definitions should be read from the active DynamoDB table configuration before making schema changes.

## 7. Incident lifecycle

1. A fridge sends readings within the operating range and is marked HEALTHY.
2. A reading outside 2–8°C moves the state into a suspected excursion state while the system tracks duration.
3. If the excursion persists for the configured five-minute threshold, the system records a confirmed incident and attempts an initial SNS alert.
4. Staff can acknowledge the incident. The incident then appears as ACKNOWLEDGED.
5. If an OPEN or ACKNOWLEDGED incident remains unresolved beyond 30 minutes, the watchdog attempts an escalation notification.
6. When safe readings resume, the ingestion logic can automatically resolve the active incident. The incident record remains available for review.

The main high-temperature breach path, incident creation, acknowledgement, and recovery/resolution have been exercised in the current lab. Boundary conditions, low-temperature breach, and watchdog escalation remain separate validation items.

## 8. Duplicate-alert control

A retry can happen when a Lambda function or upstream service does not receive a successful response even though part of the work has already happened. Without protection, the same incident could generate repeated notifications.

ColdPulse uses a stored notification marker and conditional DynamoDB updates so that only the invocation that successfully claims the notification state should publish the alert. The watchdog also stores markers for stale alerts and escalation alerts. Its retry path is designed to clear a marker and raise an error when SNS publishing throws an exception, allowing a later scheduled run to retry.

This is an application-level duplicate-reduction design, not an absolute exactly-once guarantee across DynamoDB and SNS.

## 9. Watchdog behaviour

The EventBridge schedule invokes `ColdPulse-Stale-Watchdog` every five minutes.

- **Stale fridge detection:** If a fridge has not reported for more than 10 minutes, it changes the state to STALE and the watchdog attempts a notification.
- **Incident escalation:** If an OPEN or ACKNOWLEDGED incident is more than 30 minutes old and has not yet been escalated, the watchdog records an escalation marker and attempts to publish an escalation notification.

The Lambda and schedule are deployed. A full timed test of stale detection, stale-alert deduplication, escalation, and escalation deduplication remains to be recorded.

## 10. Dashboard capabilities and deployment

The React dashboard is **implemented, built, and deployed** as a static application. Its production files are stored in a private S3 bucket and delivered through CloudFront Origin Access Control (OAC). S3 public access remains blocked.

The current dashboard URL is:

https://d1zyvt9b5zjxe.cloudfront.net

The dashboard currently includes:
- Fridge cards and current status.
- Summary counts for healthy, suspected, breach, stale, and open-incident states.
- Historical temperature readings/charting.
- Recent readings.
- Incident register with acknowledgement and resolution actions.
- Demo controls for normal, spike, sustained-breach, and recovery scenarios.
- Daily compliance summary.
- Date selection, report refresh, and CSV export.

The dashboard was opened from the deployed CloudFront distribution and observed displaying data returned by the AWS API. The build was generated with Vite and uploaded to S3. The dashboard's breach-test control was updated to send a baseline safe reading followed by timestamped out-of-range readings so the five-minute incident condition can be demonstrated without waiting five real minutes.

A fridge card is created when the backend receives a reading with a new `fridgeId`; there is no separate fridge-registration form in the current dashboard. The simulator created additional fridge records for `FRIDGE-DASH-002` and `FRIDGE-DASH-003`.

## 11. Reports: what is implemented versus proposed

The proposal discussed a daily compliance report including safe-time percentage, incident count, longest breach, and MKT. The current deployed report endpoints are:

- `GET /reports/daily`
- `GET /reports/daily.csv`

The current report computes total readings, safe readings, out-of-range readings, a reading-count-based compliance percentage, incident count, and per-fridge minimum/maximum temperatures and compliance.

**Important limitation:** the current report is based on a bounded scan of up to 500 records per scanned table and calculates compliance from the readings counted. It does not calculate continuous safe-time percentage, MKT, or longest breach duration. It is generated when the API is requested; a separate daily scheduled compliance Lambda/EventBridge job has not been verified as deployed.

## 12. Deployment and hosting

The current AWS Academy deployment is in `us-east-1`, account `891377315656`, using the `LabRole` execution role.

The current API base URL is:

```
https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com
```

The dashboard is published at:

```
https://d1zyvt9b5zjxe.cloudfront.net
```

The dashboard bucket `coldpulse-dashboard-891377315656` is private. Its policy grants read access to the CloudFront service principal scoped to the current distribution. The AWS Academy environment is temporary; the CloudFront URL is usable while the underlying distribution and origin resources remain provisioned and enabled.

## 13. Testing status

The following core workflows have been exercised in the current AWS account:

- API read routes returned HTTP 200 and the daily JSON report returned data.
- The dashboard loaded through CloudFront and displayed data from the API.
- A single out-of-range reading produced `SPIKE_SUSPECT` without creating an incident at that point.
- The sustained high-temperature demo produced `BREACH`, created an `OPEN` incident, and the Lambda response reported `alertSent: true` (SNS publish call succeeded).
- Incident acknowledgement and recovery/automatic resolution were exercised.
- The daily JSON report and CSV export were exercised.
- Simulator requests created additional fridge records for multiple fridge IDs.

Still to validate separately: low-temperature sustained breach, stale-fridge detection, stale-alert deduplication, timed incident escalation, escalation deduplication, SNS failure/retry, confirmed email receipt in the rebuilt account, and the next lab-session restart.

See [Testing plan and viva notes](testing-and-viva.md) for the test matrix.

## 14. Known limitations and risks

1. The project uses simulated readings; physical sensors and calibration have not been validated.
2. The current report is sample-based rather than a continuous time-in-range calculation.
3. The report scan is bounded to 500 records, so larger datasets may not be fully represented.
4. Stale detection, escalation, deduplication, retry, and several boundary cases still require timed or failure-path validation.
5. API CORS currently allows `*`; this is not authentication and should be tightened for a more controlled deployment.
6. No complete identity/authentication layer for dashboard users has been verified.
7. SNS publish succeeded in the breach demo; delivery to a recipient inbox in the rebuilt account should be confirmed separately.
8. AWS Academy lab resources may be removed when the lab expires or is reset.
9. Some S3 bucket management is performed outside Terraform because the AWS Academy role explicitly denies the Object Lock configuration read used by the Terraform provider.
10. The system is an educational prototype, not a certified or validated medical product.

## 15. Next work recommended

1. Keep the backend, watchdog, simulator, dashboard, and Terraform source synchronized with the deployed files.
2. Record evidence for the remaining stale, escalation, low-temperature, and notification retry tests.
3. Confirm deployed DynamoDB key schemas before schema changes.
4. Decide whether daily compliance should remain an on-demand endpoint or become a scheduled report job.
5. Improve report calculations if the project requires safe-time percentage, longest breach, or MKT.
6. Tighten API access controls and CORS before any wider deployment.
7. Keep a restorable backup of source files and Terraform state; do not commit Terraform state to a public repository.

## 16. Overall summary

ColdPulse has a deployed serverless monitoring prototype: telemetry ingestion, persistent state/history, incident records, SNS alert publishing, scheduled stale/escalation checks, a live React dashboard, and daily JSON/CSV reporting. The dashboard is not merely planned: it is built, uploaded to private S3, and served through CloudFront. Core high-temperature breach, incident, acknowledgement, recovery, and report workflows have been exercised. The remaining work is focused on timed watchdog scenarios, edge/failure-path validation, documentation evidence, and clearly distinguishing implemented behaviour from the original proposal's broader targets.
