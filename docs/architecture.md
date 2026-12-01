# ColdPulse — Architecture and Data Flow

## 1. Architecture overview

ColdPulse has six implemented logical layers:

1. **Device/simulator layer** — simulated fridges generate timestamped temperature readings.
2. **API and ingestion layer** — API Gateway receives requests and invokes the ingestion Lambda.
3. **Persistence layer** — DynamoDB stores current state, historical readings, and incident records.
4. **Alerting and automation layer** — SNS delivers notifications; EventBridge invokes the watchdog Lambda.
5. **Dashboard layer** — the implemented React application reads the API and presents operational information.
6. **Infrastructure layer** — Terraform manages AWS resources where configured; the dashboard S3 bucket is managed separately because of an AWS Academy policy restriction.

## 2. Current deployed flow

```mermaid
flowchart TD
    Device["Python simulator / simulated fridge"]
    API["API Gateway HTTP API"]
    Ingest["Lambda: ColdPulse-Temperature-Ingestion"]
    State[("DynamoDB: ColdPulse_FridgeState")]
    Readings[("DynamoDB: ColdPulse_Readings")]
    Incidents[("DynamoDB: ColdPulse_Incidents")]
    SNS["SNS: ColdPulse-Temperature-Alerts"]
    Schedule["EventBridge schedule: every 5 minutes"]
    Watchdog["Lambda: ColdPulse-Stale-Watchdog"]
    Bucket["Private S3 dashboard bucket"]
    CDN["CloudFront distribution + OAC"]
    React["Deployed React dashboard"]

    Device -->|"POST /"| API
    API --> Ingest
    Ingest --> Readings
    Ingest <--> State
    Ingest -->|"confirmed sustained breach"| Incidents
    Ingest -->|"initial alert"| SNS

    Schedule --> Watchdog
    Watchdog --> State
    Watchdog --> Incidents
    Watchdog -->|"stale / escalation alert"| SNS

    CDN --> Bucket
    React --> CDN
    React <-->|"GET data / POST incident actions"| API
```

The report endpoints are served by the ingestion Lambda/API. A separate scheduled daily-report Lambda was part of the proposal, but has not been verified as deployed.

## 3. Current live deployment

The current AWS Academy deployment is in `us-east-1`, account `891377315656`.

- **React dashboard:** https://d1zyvt9b5zjxe.cloudfront.net
- **API base URL:** `https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com`
- **CloudFront distribution:** `E2T5765J1O7L63`
- **S3 dashboard bucket:** `coldpulse-dashboard-891377315656`

The dashboard is implemented, built, uploaded to the private S3 bucket, and served through CloudFront OAC. The distribution was observed in the `Deployed` state, its origin was the dashboard S3 bucket, and the CloudFront URL opened the dashboard. The bucket has all four S3 Block Public Access settings enabled, `BucketOwnerEnforced` ownership, and a bucket policy scoped to the CloudFront distribution. The browser loads the React app from CloudFront and then makes API requests to API Gateway. The bucket is not public.

## 4. Service responsibilities

| Component | Responsibility |
|---|---|
| API Gateway | Exposes HTTPS endpoints for readings and dashboard data |
| Ingestion Lambda | Validates input, persists readings, calculates fridge state, creates/resolves incidents, handles API requests |
| FridgeState table | Latest reading, heartbeat/status, breach tracking, active incident and alert markers; observed attributes include `lastReadingTime`, `temperature`, `breachStartTime`, and `staleAlertSentAt` |
| Readings table | Historical telemetry with TTL |
| Incidents table | Incident lifecycle and alert/escalation metadata |
| SNS topic | Notification fan-out to configured subscribers |
| EventBridge | Periodically invokes watchdog |
| Watchdog Lambda | Detects silent fridges and escalates unresolved incidents |
| S3 | Stores the production React dashboard files privately |
| CloudFront | Browser-facing delivery endpoint for the dashboard while AWS resources remain available |
| Terraform | Infrastructure-as-code definitions for managed resources |
| React + Vite | Implemented and deployed browser dashboard |

## 5. Reading ingestion sequence

```mermaid
sequenceDiagram
    participant S as Simulator
    participant A as API Gateway
    participant L as Ingestion Lambda
    participant R as Readings table
    participant F as FridgeState table
    participant I as Incidents table
    participant N as SNS

    S->>A: POST / with fridgeId, temperature, timestamp
    A->>L: Invoke handler
    L->>L: Validate payload and temperature
    L->>R: Store reading (90-day TTL)
    L->>F: Read previous fridge state
    L->>L: Determine HEALTHY / SPIKE_SUSPECT / BREACH
    L->>F: Update latest fridge state
    opt Sustained breach reaches threshold
        L->>I: Create incident with duplicate protection
        L->>N: Publish initial alert
    end
    opt Safe reading / recovery
        L->>I: Resolve active incident when applicable
    end
    L-->>A: JSON response
    A-->>S: HTTP response
```

The current route is `POST /`. The earlier project proposal used `POST /readings`; use the implemented route unless the API is deliberately changed.

## 6. Watchdog sequence

```mermaid
sequenceDiagram
    participant E as EventBridge
    participant W as Watchdog Lambda
    participant F as FridgeState
    participant I as Incidents
    participant N as SNS

    E->>W: Invoke every 5 minutes
    W->>F: Inspect lastReadingTime values
    opt No reading for more than 10 minutes
        W->>F: Mark STALE and claim stale alert marker
        W->>N: Publish stale-device notification
    end
    W->>I: Inspect unresolved incidents
    opt OPEN / ACKNOWLEDGED older than 30 minutes
        W->>I: Claim escalation marker
        W->>N: Publish escalation notification
    end
```

Conditional state updates and stored markers reduce duplicate alerts. A failed SNS publish is intended to release its marker so a future watchdog run can retry. In a watchdog test, the fridge state's `lastReadingTime` was `17:56:54 UTC` and `staleAlertSentAt` was `18:11:01 UTC`, an elapsed interval of approximately 14 minutes 7 seconds. This is consistent with the configured greater-than-10-minute stale threshold and five-minute schedule, and is evidence that the stale-alert path was triggered. It does not prove that an email reached the recipient inbox. Deduplication across repeated watchdog runs, the greater-than-30-minute escalation path, and the SNS failure/retry path still require separate validation.

## 7. Dashboard data flow

The React dashboard is a completed, deployed static application. Vite builds the source in `dashboard/` into production files in `dist/`. Those files are stored in a private S3 bucket. CloudFront accesses the origin using an origin access control configuration. The browser loads the app from CloudFront and then makes API requests to API Gateway.

The dashboard currently displays fridge status, historical temperature data, recent readings, incidents, acknowledgement/resolution actions, daily report data, and CSV export. The dashboard's controlled breach-test button sends timestamped readings to demonstrate the sustained-breach incident workflow.

The S3 bucket should not be made public merely to make the website work. The intended access path is browser → CloudFront → private S3 origin.

## 8. Temperature and status model

| Fridge status | Meaning |
|---|---|
| HEALTHY | Latest temperature is within 2–8°C and there is no active confirmed breach |
| SPIKE_SUSPECT | A reading is outside the configured range, but the sustained duration threshold has not yet been met |
| BREACH | Out-of-range condition has persisted to the configured five-minute threshold |
| STALE | No reading has been received for more than ten minutes |

Incident status is tracked separately:

| Incident status | Meaning |
|---|---|
| OPEN | Confirmed incident requires attention |
| ACKNOWLEDGED | Staff member has acknowledged the incident |
| RESOLVED | Incident has been closed, either by a staff action or recovery logic |

## 9. Data model overview

| Table | Purpose | Retention / notes |
|---|---|---|
| `ColdPulse_FridgeState` | One latest-state item per fridge | Current operational state and alert markers |
| `ColdPulse_Readings` | Historical temperature telemetry | 90-day TTL configured |
| `ColdPulse_Incidents` | Confirmed incident records | Retained for incident review; no TTL documented here |

The live fridge-state records observed during testing included `lastReadingTime`, `temperature`, `breachStartTime`, and `staleAlertSentAt`. These are observed item attributes, not a complete statement of every table attribute. The key schema should be checked against the live DynamoDB table definitions before changing code or writing migration scripts. This document intentionally avoids asserting unverified partition/sort key definitions.

## 10. Important architecture boundaries

- The Python simulator represents sensors; no physical sensor integration is asserted.
- SNS publish succeeded during the confirmed high-temperature breach demo. Delivery to a recipient inbox in the rebuilt account should be verified separately.
- The daily report is currently calculated on request through API routes. A scheduled daily aggregation pipeline and dedicated compliance table are design targets, not confirmed deployed components.
- The daily compliance percentage is based on counted readings, not a continuous safe-time calculation; MKT and longest-breach measures are not currently calculated.
- API CORS currently includes wildcard origin access. CORS is a browser policy, not authentication.
- The AWS Academy lab environment is temporary; infrastructure availability depends on the lab and the resources remaining provisioned.
