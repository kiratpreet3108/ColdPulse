# ColdPulse — Testing Plan and Viva Notes

## 1. What has been smoke-checked

The following checks were recorded during implementation:

| Check | Recorded result |
|---|---|
| Daily JSON report endpoint | Returned report data |
| Daily CSV report endpoint | Returned CSV content |
| Dashboard from CloudFront | Loaded successfully in browser |
| Dashboard controls | Exercised in browser |
| SNS email subscription | Subscription confirmation observed |
| Watchdog Lambda deployment | Reported Active / Successful |

These are smoke checks, not proof that every end-to-end workflow is correct.

## 2. End-to-end test checklist

Run the tests against a controlled test fridge ID and record the timestamp, API response, resulting DynamoDB state, notification evidence, and dashboard result.

| Test | Procedure | Expected result | Status |
|---|---|---|---|
| Normal temperature | Send repeated readings between 2°C and 8°C | Fridge remains HEALTHY; readings are stored | Pending full E2E |
| Brief high spike | Send a short out-of-range sequence that recovers before five minutes | Should not create a confirmed sustained-breach incident | Pending full E2E |
| Sustained high breach | Keep sending readings above 8°C for at least five minutes | BREACH state, incident record, initial SNS alert | Pending full E2E |
| Low-temperature breach | Send readings below 2°C for at least five minutes | Sustained breach is detected | Pending full E2E |
| Recovery | Return an incident fridge to the safe range | Fridge returns to HEALTHY; active incident is resolved according to ingestion logic | Pending full E2E |
| Acknowledge | Call the incident acknowledge route | Incident status changes to ACKNOWLEDGED | Pending full E2E |
| Manual resolve | Call the incident resolve route | Incident status changes to RESOLVED | Pending full E2E |
| Stale fridge | Stop sending readings for more than ten minutes and allow watchdog execution | Fridge becomes STALE and stale notification is attempted | Pending full E2E |
| Stale-alert deduplication | Leave the fridge stale over multiple watchdog runs | Only one stale alert is sent for the same stale period | Pending full E2E |
| Incident escalation | Leave an OPEN/ACKNOWLEDGED incident unresolved beyond 30 minutes | Escalation marker and escalation notification are produced | Pending full E2E |
| Escalation deduplication | Allow further watchdog runs after escalation | No repeated escalation for the same incident | Pending full E2E |
| SNS retry | Simulate or inspect a failed publish path safely | Marker is released on publish exception so a later run can retry | Pending full E2E |
| Report date filter | Request report for a selected date | Response is scoped to requested date | Smoke check only |
| CSV export | Download the daily CSV route | Valid CSV is returned | Smoke check completed |
| Multiple fridges | Send readings for more than one fridge | State, readings, incidents, and report group correctly by fridge | Pending full E2E |
| Lab restart | Reopen AWS Academy lab and inspect resources | Deployment can be restored or missing resources identified | Pending |

## 3. Evidence to capture

For a strong project demonstration, capture:

1. A normal reading request and its response.
2. Fridge state in DynamoDB after the normal reading.
3. A sustained breach and the created incident record.
4. The SNS email notification.
5. The dashboard showing the breach and incident.
6. Acknowledgement and resolution actions.
7. A stale-device transition and stale alert.
8. An escalation event after the configured duration.
9. The JSON daily report and downloaded CSV.
10. The CloudFront dashboard URL and the API route responses.

Do not mark a test complete based only on a screenshot of the frontend. Where possible, show the corresponding API response or DynamoDB record.

## 4. Known technical limitations to explain honestly

- The report compliance percentage is based on sampled readings, not elapsed time.
- The report scan is currently bounded to 500 records.
- MKT and longest breach are described in the proposal but are not present in the verified report implementation.
- The separate daily scheduled compliance computation in the original diagram is not confirmed as deployed; the current report is generated through API requests.
- A full end-to-end run of breach, stale, escalation, acknowledgement, and recovery has not yet been recorded.
- The deployment uses an AWS Academy lab environment and may not persist after lab expiration/reset.
- The API currently uses wildcard CORS and has no verified user authentication layer.
- The application uses simulated sensor data and is not a validated clinical monitoring product.

## 5. Viva questions and suggested answers

### Why use AWS Lambda instead of a continuously running server?

The workload is event-driven. A Lambda function can run when a reading arrives or when EventBridge triggers the watchdog, without maintaining a server process between events. This suits variable or bursty sensor reporting.

### Why use DynamoDB?

The application needs quick reads and writes for device state, readings, and incidents. DynamoDB is a managed NoSQL database and integrates directly with Lambda. It avoids managing database servers. The table access patterns and key schema should be matched to the actual queries as the dataset grows.

### Why use API Gateway?

It exposes HTTPS routes to receive sensor readings and to serve data requested by the React dashboard. API Gateway invokes the backend Lambda without requiring a separately hosted API server.

### Why use EventBridge in addition to reading-triggered Lambda?

A reading-triggered function cannot detect that a device has stopped sending readings, because no new request arrives. EventBridge invokes the watchdog on a schedule so silence can be detected. The watchdog also checks whether unresolved incidents have passed the escalation threshold.

### How does ColdPulse avoid treating every short spike as a confirmed incident?

It tracks the time an out-of-range condition begins and compares the duration with the configured five-minute threshold. The purpose is to distinguish a short disturbance from a sustained excursion. This behaviour still needs end-to-end testing across boundary cases.

### How are duplicate alerts reduced?

The application stores alert markers and uses conditional DynamoDB updates so only one invocation claims the initial/stale/escalation notification state. This reduces duplicate notifications caused by concurrent invocations or retries. It is not a mathematically absolute exactly-once guarantee across DynamoDB and SNS.

### What happens if a fridge stops reporting?

The watchdog compares the last-seen timestamp with the current time. After more than ten minutes without a reading, it marks the fridge STALE and attempts to notify subscribers.

### What happens when a breach remains unresolved?

The watchdog checks OPEN and ACKNOWLEDGED incidents. When an incident is older than 30 minutes and has not been escalated, it records an escalation marker and attempts to publish an escalation alert.

### What is the difference between a fridge status and an incident status?

Fridge status describes the current operational state of a device (HEALTHY, SPIKE_SUSPECT, BREACH, STALE). Incident status describes the response workflow for a confirmed event (OPEN, ACKNOWLEDGED, RESOLVED).

### Why S3 and CloudFront for the dashboard?

The React application builds into static files. S3 stores those files, while CloudFront provides the browser-facing delivery layer. The bucket remains private and CloudFront accesses it through origin access control.

### What does Terraform provide?

Terraform describes infrastructure in configuration files so resources can be inspected and provisioned in a repeatable way. In this project, the state and existing-resource ownership must be handled carefully because some dashboard resources were managed separately during deployment.

### What are the current limitations of the daily report?

It calculates count-based compliance using the readings included in its bounded scan. It does not yet calculate continuous safe-time percentage, MKT, or longest breach duration. A separate scheduled daily aggregation job is also not verified as deployed.

### Is ColdPulse ready for actual vaccine storage operations?

No. It is an academic prototype using simulated input. Real use would require calibrated hardware, network/power resilience, authentication, security review, validated alert handling, auditability, appropriate operational procedures, and relevant regulatory/quality validation.

## 6. Suggested live demonstration sequence

1. Open the CloudFront dashboard.
2. Show the fridge list and current healthy state.
3. Trigger a normal reading and refresh the dashboard.
4. Trigger a brief spike and show the suspected state without claiming a confirmed incident.
5. Trigger a sustained breach and show the incident and notification.
6. Acknowledge the incident through the dashboard.
7. Show the report page and export the CSV.
8. Explain stale detection and escalation using the watchdog configuration; demonstrate them only if the required waiting period/test setup is available.
9. Close with the architecture and limitations.

Avoid trying to wait 30 minutes during a short viva unless the escalation scenario has been prepared in advance with a safe test configuration. Do not silently alter production thresholds without recording the change.
