# ColdPulse — Comprehensive Project Report

*An informal, detailed reading document for the project team*

## 1. What ColdPulse is

ColdPulse is a cloud-based monitoring and incident-response prototype for temperature-sensitive products such as vaccines. Refrigerators and transport containers used for vaccine storage must be maintained within a controlled temperature range. The project uses **2°C to 8°C** as its operating range.

The central idea is to replace periodic manual checks with a stream of temperature readings that can be processed as they arrive. The system keeps the latest known state of each fridge, stores readings for later review, detects sustained out-of-range conditions, and notifies staff. It also checks for devices that stop reporting, because a silent sensor or a disconnected refrigerator can be as important as a high or low temperature.

The project is built around AWS managed/serverless services so that compute and storage can respond to incoming events without maintaining a continuously running application server.

## 2. The problem being addressed

A cold-chain team needs to know more than the current temperature on a display. It needs a usable record of what happened and a way to distinguish a temporary disturbance from a sustained problem.

The project is intended to address these operational problems:

1. **Delayed detection:** Manual recording can leave a temperature excursion undiscovered until the next check.
2. **Short-lived spikes:** A brief disturbance, such as a door opening, should not automatically be treated the same as a sustained cooling failure.
3. **Silent devices:** A sensor may stop sending readings because of power loss, network loss, or device failure. Without a heartbeat check, the absence of data can go unnoticed.
4. **Follow-up:** A confirmed incident needs a visible status so that staff can acknowledge it and later resolve it.
5. **Review and reporting:** Staff need a history of readings and a daily summary rather than only a live temperature display.

ColdPulse demonstrates a software workflow for these issues. It does not itself provide physical sensors, sensor calibration, power backup, or network redundancy.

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

A simulated refrigerator sends a JSON payload containing a fridge identifier, temperature, and timestamp to the API. API Gateway forwards the request to the ingestion Lambda.

The ingestion function validates the incoming data, records the reading, and updates the latest known state for the fridge. It compares the temperature with the configured 2–8°C range and uses the previous state and timestamps to decide whether an out-of-range condition is still a temporary suspicion or has lasted long enough to become a confirmed breach.

A confirmed sustained breach creates an incident record and triggers an SNS notification. The system uses state markers/conditional updates to reduce duplicate notifications on retries. A safe reading can move the fridge back to a healthy state and the current ingestion logic can automatically resolve an active incident after recovery.

The dashboard reads the API endpoints and displays fridge state, historical readings, incidents, and daily summaries.

## 5. AWS services and their roles

| Service | Role in ColdPulse |
|---|---|
| Amazon API Gateway (HTTP API) | Public HTTPS entry point for telemetry and dashboard API requests |
| AWS Lambda — ingestion | Validates readings, stores telemetry, maintains fridge state, creates/resolves incidents, and serves API routes |
| Amazon DynamoDB | Stores fridge state, historical readings, and incident records |
| Amazon SNS | Delivers email notifications for configured subscriptions; the same topic is used by alert workflows |
| Amazon EventBridge | Invokes the watchdog on a five-minute schedule |
| AWS Lambda — watchdog | Checks for stale fridges and escalates unresolved incidents |
| Amazon S3 | Stores the built static dashboard files; bucket is configured as private |
| Amazon CloudFront | Serves the dashboard using origin access control rather than public S3 bucket access |
| Terraform | Defines/manages infrastructure resources |
| CloudWatch | AWS service logs and operational diagnostics |
| React + Vite | Browser-based dashboard |
| Python | Backend Lambda implementation and sensor simulation tooling |

## 6. Data storage at a high level

ColdPulse uses three DynamoDB tables:

### 6.1 `ColdPulse_FridgeState`

Stores the latest known state of each fridge, including its current temperature, last-seen timestamp, status, breach tracking information, and active incident references/notification markers.

### 6.2 `ColdPulse_Readings`

Stores individual temperature readings for history and reporting. A 90-day TTL is configured so old readings can expire automatically. TTL deletion in DynamoDB is asynchronous; it should not be treated as an exact deletion deadline.

### 6.3 `ColdPulse_Incidents`

Stores confirmed incidents and their lifecycle state. The application supports OPEN, ACKNOWLEDGED, and RESOLVED statuses. Acknowledgement and resolution actions are exposed through the API.

The exact deployed key definitions should be read from the active DynamoDB table configuration before making schema changes. This report describes each table's purpose rather than assuming every key attribute from the original design document matches the final deployed tables.

## 7. Incident lifecycle

The intended lifecycle is:

1. A fridge sends readings within the operating range and is marked HEALTHY.
2. A reading outside 2–8°C moves the state into a suspected excursion state while the system tracks duration.
3. If the excursion persists for the configured five-minute threshold, the system records a confirmed incident and sends an initial alert.
4. Staff can acknowledge the incident. The incident then appears as ACKNOWLEDGED.
5. If an OPEN or ACKNOWLEDGED incident remains unresolved beyond 30 minutes, the watchdog attempts an escalation notification.
6. When safe readings resume, the ingestion logic can automatically resolve the active incident. The incident record remains available for review.

The exact behaviour at threshold boundaries, repeated incident periods, and concurrent updates must be confirmed by the pending end-to-end tests.

## 8. Duplicate-alert control

A retry can happen when a Lambda function or an upstream service does not receive a successful response even though part of the work has already happened. Without protection, the same incident could generate repeated notifications.

ColdPulse uses a stored notification marker and conditional DynamoDB updates so that only the invocation that successfully claims the notification state should publish the alert. The watchdog also stores markers for stale alerts and escalation alerts. Its retry path is designed to clear a marker and raise an error when SNS publishing throws an exception, allowing a later scheduled run to retry.

This is an application-level duplicate-reduction design. It should not be described as an absolute guarantee of exactly-once delivery across DynamoDB and SNS, because those two services do not participate in one shared atomic transaction.

## 9. Watchdog behaviour

The EventBridge schedule invokes `ColdPulse-Stale-Watchdog` every five minutes.

The watchdog performs two main checks:

- **Stale fridge detection:** If a fridge has not reported for more than 10 minutes, it changes the state to STALE and attempts to send a notification. A marker prevents repeated stale alerts during the same stale period.
- **Incident escalation:** If an OPEN or ACKNOWLEDGED incident is more than 30 minutes old and has not yet been escalated, it marks the escalation and publishes an escalation notification.

A new reading can restore a stale fridge to an active status. The ingestion path replaces the latest fridge state on each reading, so the stale-alert marker is cleared when a new reading arrives. This allows a later, separate period of silence to generate another stale alert.

## 10. Dashboard capabilities

The React dashboard is hosted as a static application in S3 and delivered through CloudFront. The S3 bucket is private, with public access blocked; CloudFront accesses it through an origin access control arrangement.

The dashboard currently includes:

- Fridge cards and current status.
- Historical temperature readings/charting.
- Recent readings.
- Incident register.
- Demo controls used to produce sample conditions.
- Daily compliance summary.
- Date selection and report refresh.
- CSV export for a daily report.

The UI was observed loading from the deployed CloudFront distribution and dashboard controls were exercised. The full range of live incident transitions still requires end-to-end testing.

## 11. Reports: what is implemented versus proposed

The proposal discussed a daily compliance report including safe-time percentage, incident count, and longest breach, and also mentioned MKT. The current deployed report endpoints are:

- `GET /reports/daily`
- `GET /reports/daily.csv`

The current report computes totals for readings, safe readings, out-of-range readings, a reading-count-based compliance percentage, incident count, and per-fridge minimum/maximum temperatures and compliance.

**Important limitation:** the current report is based on a bounded scan of up to 500 records per scanned table and calculates compliance from the readings counted. It does not currently calculate continuous safe-time percentage, MKT, or longest breach duration. It is also generated when the API is requested; a separate daily scheduled compliance Lambda/EventBridge job has not been verified as deployed.

## 12. Deployment and hosting

The AWS environment was deployed in `us-east-1` in an AWS Academy lab account using the `LabRole` execution role. The API, DynamoDB tables, SNS topic, Lambda functions, EventBridge schedule, S3 bucket, and CloudFront distribution were created/configured in that environment.

The current API base URL recorded for the deployment is:

```
https://vax8ybkb80.execute-api.us-east-1.amazonaws.com
```

Deployment-specific endpoints can change if resources are recreated, so they should be treated as environment values rather than permanent project constants.

The frontend bucket is private and served via CloudFront. The AWS Academy lab environment may remove resources when the lab is stopped, reset, or expires. Therefore, a public CloudFront URL should not be considered permanently available unless the underlying resources remain provisioned.

## 13. Testing status

Some smoke checks have been completed:

- The daily report JSON route returned report data.
- The CSV report route returned CSV content.
- The dashboard was observed loading from CloudFront.
- Dashboard controls were exercised.
- The SNS email subscription was confirmed.
- The watchdog Lambda deployment was shown as Active/Successful.

The complete end-to-end scenario suite has not yet been completed. In particular, the project still needs repeatable tests for short spikes, sustained breaches, duplicate alert prevention, stale devices, escalation, manual acknowledgement, manual resolution, automatic recovery, and behaviour after the AWS lab is restarted.

See [Testing plan and viva notes](testing-and-viva.md).

## 14. Known limitations and risks

1. The project uses simulated readings; physical sensors and calibration have not been validated.
2. The current report is sample-based rather than a continuous time-in-range calculation.
3. The report scan is bounded to 500 records, so larger datasets may not be fully represented.
4. Full end-to-end testing is pending.
5. API CORS currently allows `*`; this is not authentication and should be tightened for a more controlled deployment.
6. No complete identity/authentication layer for dashboard users has been verified.
7. SNS email delivery depends on subscription confirmation and provider delivery; SMS delivery has not been verified.
8. AWS Academy lab resources may be removed when the lab expires or is reset.
9. The repository now contains the core source and Terraform snapshot, but the checked-in Terraform does not fully match some manual adjustments made in the live AWS lab.
10. The system is an educational prototype, not a certified or validated medical product.

## 15. Next work recommended

1. Keep the backend, watchdog, simulator, dashboard, and Terraform source in the repository synchronized with the files used for live deployment.
2. Run the scenario checklist in [Testing plan and viva notes](testing-and-viva.md).
3. Record test evidence: API response, DynamoDB state, incident lifecycle, SNS notification, and dashboard result.
4. Confirm deployed DynamoDB key schemas and Terraform state ownership before further infrastructure changes.
5. Decide whether daily compliance should remain an on-demand endpoint or become a scheduled report job.
6. Improve report calculations if the project needs safe-time percentage, longest breach, or MKT.
7. Tighten API access controls and CORS before any wider deployment.
8. Keep a restorable backup of source files and Terraform state; do not commit Terraform state to a public repository.

## 16. Overall summary

ColdPulse has a working serverless monitoring foundation: telemetry ingestion, persistent state/history, incident records, SNS alerting, scheduled stale/escalation checks, a React dashboard, and daily JSON/CSV reporting. The key work remaining is not to redesign the entire idea, but to publish the source code cleanly, finish scenario-based validation, document evidence, and clearly distinguish the currently implemented behaviour from the original proposal's broader targets.
