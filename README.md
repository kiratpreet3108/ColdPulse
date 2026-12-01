# ColdPulse

**A serverless cloud-based vaccine cold-chain monitoring and incident response system**

ColdPulse is an academic prototype for monitoring temperature readings from simulated vaccine refrigerators or containers. It uses AWS serverless services to ingest telemetry, maintain the latest device state, detect sustained temperature excursions, raise notifications, identify silent devices, and present operational data in a React dashboard.

The target storage range used by the project is **2°C to 8°C**.

## Project at a glance

- **Telemetry ingestion:** HTTP API Gateway endpoint backed by an AWS Lambda function.
- **Persistence:** DynamoDB tables for fridge state, readings, and incidents.
- **Alerting:** Amazon SNS for incident, stale-device, and escalation notifications.
- **Scheduled checks:** EventBridge invokes a watchdog Lambda every five minutes.
- **Dashboard:** React + Vite static application hosted in a private S3 bucket and delivered through CloudFront.
- **Infrastructure:** Terraform configuration for the AWS resources.
- **Reports:** Daily JSON summaries and CSV export are exposed through the API.

## Repository layout

```text
ColdPulse/
├── backend/
│   ├── lambda_function.py       # API + temperature-reading ingestion
│   ├── watchdog.py              # stale-device and incident-escalation Lambda
│   ├── lambda_function.zip      # Lambda package referenced by Terraform
│   ├── watchdog.zip             # watchdog package referenced by Terraform
│   └── package-lambdas.sh       # regenerate both deployment ZIPs
├── simulator/
│   └── simulator.py             # simulated temperature-reading client
├── dashboard/
│   ├── src/                     # React application and styles
│   ├── public/                  # static dashboard assets
│   └── package.json             # Vite/React scripts and dependencies
├── infra/
│   ├── *.tf                     # Terraform configuration
│   └── .terraform.lock.hcl      # AWS provider lock
└── docs/                        # project, API, architecture, test and operations notes
```

## Current implementation snapshot

The AWS environment has been deployed and the dashboard has been observed loading from CloudFront. The daily report JSON and CSV endpoints have also been exercised. A full end-to-end validation of every incident and failure scenario is still pending.

The current daily report calculates compliance from the readings counted in its scan. It is **sample-based compliance**, not a continuous safe-time calculation. The current report does not calculate Mean Kinetic Temperature (MKT) or longest breach duration. See [Implementation status](docs/implementation-status.md).

The API's current ingestion route is `POST /`. The project proposal originally described `POST /readings`; use the deployed route documented in [API reference](docs/api-reference.md).

## Documentation

- [Comprehensive project report](docs/project-report.md) — detailed informal explanation for project members.
- [Architecture and data flow](docs/architecture.md) — component responsibilities and event flows.
- [API reference](docs/api-reference.md) — implemented routes and request/response shapes.
- [Deployment and operations](docs/deployment-and-operations.md) — AWS environment notes and safe operating steps.
- [Testing plan and viva notes](docs/testing-and-viva.md) — validation checklist, known limitations, and presentation topics.
- [Implementation status](docs/implementation-status.md) — deployed, verified, and pending items.

## Local development

### Dashboard

```bash
cd dashboard
npm install
npm run dev
```

For a production build:

```bash
npm run build
```

### Simulator

```bash
python simulator/simulator.py --scenario normal --fridge FRIDGE-DEMO-001
```

Available scenarios are `normal`, `spike`, `breach`, `recovery`, and `demo`. The simulator defaults to the API endpoint recorded for the current deployment. Set `COLDPULSE_API_URL` to override it. Run demonstrations against a test fridge ID.

### Lambda deployment ZIPs

The ZIP files are included because the Terraform Lambda resources reference them. To regenerate them from the Python sources:

```bash
bash backend/package-lambdas.sh
```

## Important infrastructure warning

The Terraform files are the source snapshot captured from the AWS Academy project folder. Some live AWS settings were adjusted manually during deployment. In particular, the checked-in API CORS configuration and watchdog Lambda environment block do not fully reflect the final live configuration. **Do not run `terraform apply` against an existing lab environment without inspecting the current Terraform state and reviewing the complete plan.** See [Deployment and operations](docs/deployment-and-operations.md).

Terraform state, AWS credentials, session tokens, `.terraform/`, `node_modules/`, and generated dashboard `dist/` output are intentionally excluded from this repository.

## Important limitations

ColdPulse is an academic prototype, not a certified medical-device monitoring product. It does not replace calibrated sensors, validated storage equipment, regulated quality-management processes, or an approved vaccine cold-chain monitoring solution. Alert delivery, connectivity, time synchronization, and data completeness must be validated before any real-world use.

The current AWS deployment was created in an AWS Academy lab environment. Lab resources may be reset or removed when the lab ends or expires; do not assume the public dashboard or API will remain available indefinitely.

The repository contains application source and deployment configuration, but the complete end-to-end test suite is still pending. Refer to the testing guide before treating the system as fully validated.

## Configuration and secrets

Do not commit AWS credentials, access keys, session tokens, Terraform state files, private contact details, or environment-specific secrets. Keep deployment-specific values in environment configuration and protect Terraform state.
