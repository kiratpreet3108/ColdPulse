# ColdPulse

**Serverless vaccine cold-chain temperature monitoring and incident management**

ColdPulse is a cloud-based application for monitoring temperature readings from simulated vaccine refrigerators. It records readings, maintains the latest status of each fridge, identifies sustained temperature excursions, creates incidents, publishes alerts through Amazon SNS, and displays the system in a live web dashboard.

The configured safe temperature range is **2°C to 8°C**.

## Live application

| Item | Current deployment |
|---|---|
| Web dashboard | https://d1zyvt9b5zjxe.cloudfront.net |
| API base URL | `https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com` |
| AWS Region | `us-east-1` |
| S3 dashboard bucket | `coldpulse-dashboard-891377315656` |
| CloudFront distribution | `E2T5765J1O7L63` |

The React dashboard is built with Vite, stored in a private Amazon S3 bucket, and delivered to the browser through Amazon CloudFront. The S3 bucket blocks public access. CloudFront reads the bucket through an Origin Access Control (OAC) policy.

The backend API is exposed through Amazon API Gateway and processed by AWS Lambda.

## What the system does

### 1. Temperature monitoring

Each reading contains a fridge ID, temperature, and timestamp. The ingestion API stores the reading and updates the latest state for that fridge.

The configured temperature and status rules are:

| Condition | Fridge status | System action |
|---|---|---|
| Temperature between 2°C and 8°C | `HEALTHY` | Store reading and update fridge state |
| First out-of-range reading | `SPIKE_SUSPECT` | Start tracking the out-of-range period |
| Out-of-range period reaches five minutes | `BREACH` | Create an incident and publish an SNS alert |
| No reading for more than ten minutes | `STALE` | Watchdog marks the fridge stale and attempts an alert |

The five-minute breach condition is evaluated when another out-of-range reading arrives. A single high or low reading is treated as a suspected spike; it does not by itself confirm a sustained incident.

### 2. Incident management

When a sustained breach is confirmed, ColdPulse creates an incident in DynamoDB with status `OPEN`.

The incident workflow supports:

- **OPEN** — a confirmed temperature incident has been recorded.
- **ACKNOWLEDGED** — a user has acknowledged the incident through the dashboard.
- **RESOLVED** — the incident has been closed by a user action or by the recovery logic when safe readings resume.

The dashboard displays incident details and provides acknowledgement and resolution actions.

### 3. Alerts and scheduled monitoring

Amazon SNS is used to publish temperature-breach, stale-fridge, and escalation notifications.

Amazon EventBridge invokes the watchdog Lambda every five minutes. The watchdog:
- Checks fridge records for readings older than ten minutes and marks those fridges as `STALE`.
- Checks `OPEN` and `ACKNOWLEDGED` incidents for unresolved duration.
- Attempts an escalation notification when an incident is more than 30 minutes old.

### 4. Live dashboard

The dashboard is a React application hosted through private S3 and CloudFront. It refreshes its API data automatically and includes:

- Summary cards for total fridges, healthy fridges, suspected spikes, breaches, stale fridges, and open incidents.
- Individual fridge cards showing the latest temperature, status, and last reading time.
- A temperature history chart with the 2°C–8°C safe band.
- A recent-readings table with temperature classification.
- An incident register with acknowledgement and resolution controls.
- A daily compliance report with date selection.
- Per-fridge reading counts, safe/out-of-range counts, minimum and maximum temperatures, and compliance percentage.
- CSV export of the daily report.
- Demo controls for normal readings, spikes, sustained-breach simulation, and recovery.

A fridge record is created automatically when the ingestion API receives a reading with a new `fridgeId`. The current dashboard does not require a separate registration step.

### 5. Daily compliance report

The dashboard requests the report from the API:

- `GET /reports/daily` — returns the report as JSON.
- `GET /reports/daily.csv` — returns the report as CSV.

The report includes total fridges, total readings, safe readings, out-of-range readings, overall compliance, incident count, and a per-fridge breakdown. Compliance is calculated from the proportion of recorded readings that fall within 2°C–8°C.

## AWS architecture

| AWS service | How ColdPulse uses it |
|---|---|
| Amazon API Gateway (HTTP API) | Receives temperature readings and exposes dashboard data routes |
| AWS Lambda — `ColdPulse-Temperature-Ingestion` | Processes readings, updates fridge state, creates/resolves incidents, handles dashboard API requests, and publishes breach alerts |
| Amazon DynamoDB — `ColdPulse_FridgeState` | Stores the latest status and temperature for each fridge |
| Amazon DynamoDB — `ColdPulse_Readings` | Stores historical temperature readings |
| Amazon DynamoDB — `ColdPulse_Incidents` | Stores confirmed incidents and their lifecycle status |
| Amazon SNS — `ColdPulse-Temperature-Alerts` | Publishes temperature, stale-fridge, and escalation notifications |
| Amazon EventBridge — `ColdPulse-Watchdog-Schedule` | Runs the watchdog every five minutes |
| AWS Lambda — `ColdPulse-Stale-Watchdog` | Checks stale fridges and escalates unresolved incidents |
| Amazon S3 | Stores the built React dashboard privately |
| Amazon CloudFront | Serves the dashboard through an OAC-protected S3 origin |
| Terraform | Defines the AWS infrastructure resources managed through Terraform |

### Reading flow

```mermaid
flowchart TD
    Sim["Python temperature simulator"]
    API["API Gateway HTTP API"]
    Ingest["Ingestion Lambda"]
    State[("DynamoDB FridgeState")]
    Readings[("DynamoDB Readings")]
    Incidents[("DynamoDB Incidents")]
    SNS["Amazon SNS"]
    Event["EventBridge: every 5 minutes"]
    Watchdog["Watchdog Lambda"]
    S3["Private S3 dashboard"]
    CF["CloudFront + OAC"]
    UI["React dashboard"]

    Sim -->|"POST /"| API
    API --> Ingest
    Ingest --> Readings
    Ingest <--> State
    Ingest -->|"Confirmed breach"| Incidents
    Ingest -->|"Alert publish"| SNS
    Event --> Watchdog
    Watchdog --> State
    Watchdog --> Incidents
    Watchdog -->|"Stale / escalation publish"| SNS
    UI --> CF
    CF --> S3
    UI <-->|"GET data / POST incident actions"| API
```

## Repository structure

```text
ColdPulse/
├── backend/
│   ├── lambda_function.py       # Ingestion Lambda and API routes
│   ├── watchdog.py              # Stale-fridge and incident-escalation checks
│   ├── lambda_function.zip      # Ingestion Lambda deployment package
│   ├── watchdog.zip             # Watchdog Lambda deployment package
│   └── package-lambdas.sh       # Rebuilds both Lambda ZIP packages
├── dashboard/
│   ├── src/
│   │   ├── App.jsx              # React dashboard and demo controls
│   │   ├── App.css              # Dashboard styling
│   │   ├── main.jsx             # React entry point
│   │   └── index.css            # Global styles
│   ├── public/                  # Static dashboard assets
│   └── package.json             # React/Vite dependencies and scripts
├── simulator/
│   └── simulator.py             # Simulated temperature-reading client
├── infra/                       # Terraform infrastructure configuration
├── scripts/
│   └── pre-demo-check.sh        # AWS account and service health checks
└── docs/                        # Architecture, API, operations and demo guides
```

## Run the simulator

Run these commands from the project root in CloudShell. The API URL is supplied through the `COLDPULSE_API_URL` environment variable.

### Normal reading

```bash
cd ~/ColdPulse

COLDPULSE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/" \
python3 simulator/simulator.py --scenario normal --fridge FRIDGE-DASH-001
```

A reading of 5°C should return the fridge to `HEALTHY`.

### Single temperature spike

```bash
COLDPULSE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/" \
python3 simulator/simulator.py --scenario spike --fridge FRIDGE-SPIKE-TEST
```

A single 10°C reading demonstrates the `SPIKE_SUSPECT` state.

### Sustained-breach demonstration

```bash
COLDPULSE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/" \
python3 simulator/simulator.py --scenario breach --fridge FRIDGE-DEMO-001
```

The controlled demo sends a safe baseline reading, then two out-of-range readings with timestamps separated by more than five minutes. This exercises the confirmed-breach flow quickly for a presentation. The final reading should produce `BREACH`, create an `OPEN` incident, and attempt an SNS alert publish.

### Recovery

```bash
COLDPULSE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/" \
python3 simulator/simulator.py --scenario recovery --fridge FRIDGE-DEMO-001
```

A safe 5°C reading restores the fridge to `HEALTHY` and automatically resolves its active incident.

### Multiple fridges

```bash
COLDPULSE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/" \
python3 simulator/simulator.py --scenario multi-fridge
```

This sends normal readings for `FRIDGE-DASH-002` and `FRIDGE-DASH-003`. The dashboard displays them alongside any existing fridge records.

## API reference

The current API base URL is:

```text
https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com
```

| Method | Route | Purpose |
|---|---|---|
| `POST` | `/` | Submit a temperature reading |
| `GET` | `/fridges` | List latest fridge states |
| `GET` | `/readings` | List recent readings |
| `GET` | `/incidents` | List incidents |
| `POST` | `/incidents/{id}/acknowledge` | Acknowledge an incident |
| `POST` | `/incidents/{id}/resolve` | Resolve an incident |
| `GET` | `/reports/daily` | Retrieve daily report JSON |
| `GET` | `/reports/daily.csv` | Download daily report CSV |

Example reading request:

```bash
curl -X POST "https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/" \
  -H "Content-Type: application/json" \
  -d '{
    "fridgeId": "FRIDGE-EXAMPLE-001",
    "temperature": 5.0,
    "timestamp": "2026-12-01T12:00:00Z"
  }'
```

## Start the project for a demonstration

1. Start the AWS Academy Learner Lab and wait for the AWS indicator to turn green.
2. Use the `us-east-1` region.
3. Open CloudShell.
4. Go to the project folder and run the pre-demo check:

```bash
cd ~/ColdPulse
bash scripts/pre-demo-check.sh
```

5. Open the live dashboard: https://d1zyvt9b5zjxe.cloudfront.net

The pre-demo script checks the AWS account, DynamoDB tables, Lambda functions, API Gateway, S3 bucket, CloudFront distribution, and API read routes.

## Update and publish the dashboard

When dashboard source code changes, build and upload the production files:

```bash
cd ~/ColdPulse/dashboard

npm install --include=optional --no-audit --no-fund

VITE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com" npm run build

aws s3 sync dist/ s3://coldpulse-dashboard-891377315656/

aws cloudfront create-invalidation \
  --distribution-id E2T5765J1O7L63 \
  --paths "/*"
```

The S3 bucket remains private; CloudFront serves the files through its origin access control policy.

## Project documentation

- [Architecture and data flow](docs/architecture.md)
- [API reference](docs/api-reference.md)
- [Deployment and operations](docs/deployment-and-operations.md)
- [Comprehensive project report](docs/project-report.md)
- [Testing and viva notes](docs/testing-and-viva.md)
- [Live demo runbook](docs/demo-runbook.md)

