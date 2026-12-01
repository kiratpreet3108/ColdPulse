# ColdPulse

**A serverless cloud-based vaccine cold-chain monitoring and incident response system**

ColdPulse is an academic prototype that processes temperature readings from simulated vaccine refrigerators. It uses AWS managed services to store telemetry, detect sustained excursions, raise notifications, identify silent devices, and present operational data through a deployed React dashboard.

The configured storage range is **2°C to 8°C**.

## Architecture

- API Gateway HTTP API and AWS Lambda for telemetry ingestion and dashboard endpoints.
- DynamoDB tables for fridge state, readings, and incidents.
- SNS for alert notifications.
- EventBridge invokes the watchdog Lambda every five minutes.
- React + Vite dashboard hosted in a private S3 bucket and served through CloudFront Origin Access Control (OAC).
- Terraform provisions the AWS infrastructure where the AWS Academy role permits it.

## Live deployment

The current AWS Academy deployment is in `us-east-1` (account `891377315656`).

- **Dashboard:** https://d1zyvt9b5zjxe.cloudfront.net
- **API base URL:** https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com
- **S3 dashboard bucket:** `coldpulse-dashboard-891377315656`
- **CloudFront distribution:** `E2T5765J1O7L63`

The React dashboard has been built, uploaded to S3, and opened through the CloudFront URL. The bucket remains private; CloudFront is granted read access by a bucket policy scoped to the distribution.

These are AWS Academy lab resources. Availability depends on the lab account and its resources remaining provisioned. Verify the active account and resources after starting a new lab session.

## Repository layout

```text
ColdPulse/
├── backend/       # API Lambda, watchdog Lambda and deployment ZIPs
├── simulator/     # Python simulated sensor client
├── dashboard/     # Built React + Vite dashboard source
├── infra/         # Terraform configuration
├── scripts/       # Pre-demo health check
└── docs/          # Architecture, API, project, testing and operations guides
```

## Implemented dashboard capabilities

The deployed React dashboard currently displays:
- Fridge cards and live status.
- Summary counts for healthy, suspected, breach, stale, and open-incident states.
- Historical temperature chart and recent readings.
- Incident register, acknowledgement and resolution actions.
- Daily compliance report with date selection and CSV export.
- Demo controls for normal, spike, breach, and recovery readings.

A new fridge record is created when a reading arrives with a new `fridgeId`; the current application does not have a separate fridge-registration form.

## Temperature and incident behaviour

- A reading within 2–8°C is treated as safe.
- An out-of-range reading can first produce `SPIKE_SUSPECT`.
- A confirmed sustained excursion reaching the configured five-minute threshold produces `BREACH` and creates an `OPEN` incident.
- A safe recovery reading returns the fridge to `HEALTHY` and can automatically resolve its active incident.
- The watchdog separately checks for stale fridges (more than ten minutes without a reading) and unresolved incidents older than 30 minutes.

The dashboard's breach-test control uses a separate demonstration fridge and timestamped test readings to exercise the five-minute rule quickly. It is a classroom simulation shortcut, not a real-time sensor simulation.

## Documentation

- [Comprehensive project report](docs/project-report.md)
- [Architecture and data flow](docs/architecture.md)
- [API reference](docs/api-reference.md)
- [Deployment and operations](docs/deployment-and-operations.md)
- [Testing plan and viva notes](docs/testing-and-viva.md)
- [Implementation status](docs/implementation-status.md)
- [Live demo runbook](docs/demo-runbook.md)

## Local dashboard build

```bash
cd dashboard
npm install
VITE_API_URL=https://<API_ID>.execute-api.us-east-1.amazonaws.com npm run build
```

Upload the generated `dist/` contents to the private dashboard bucket and invalidate the CloudFront cache after a new build.

## Simulator

```bash
COLDPULSE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/" \
python3 simulator/simulator.py --scenario normal --fridge FRIDGE-DASH-001
```

Available scenarios: `normal`, `spike`, `breach`, `recovery`, `demo`, and `multi-fridge`. Use simulated/test fridge identifiers only.

## Current validation and limitations

Verified in the current lab:
- API read endpoints and daily JSON report returned HTTP 200.
- Dashboard loaded through CloudFront and displayed API-backed data.
- High-temperature breach produced `BREACH`, an `OPEN` incident, and a successful SNS publish response.
- Incident acknowledgement and recovery/resolution were exercised.
- Daily report and CSV export were exercised.
- Simulator requests created additional fridge records.

Still requiring separate validation:
- Stale-fridge notification and incident escalation timing/deduplication.
- Low-temperature sustained breach and notification retry/failure paths.
- New-account SNS email receipt and full AWS lab restart recovery.
- Larger multi-device/load tests.

The daily report calculates **sample-based compliance** from recorded readings. It is not a continuous time-in-range calculation and does not currently provide MKT or longest-breach metrics.

ColdPulse is an educational prototype, not a certified medical-device monitoring product. It does not replace calibrated sensors, validated equipment, or regulated operating procedures.

## Configuration and repository hygiene

Do not commit AWS credentials, session tokens, Terraform state, `.terraform/`, `node_modules/`, private keys, or generated build output.
