# ColdPulse

**A serverless cloud-based vaccine cold-chain monitoring and incident response system**

ColdPulse is an academic prototype for monitoring temperature readings from simulated vaccine refrigerators or containers. It uses AWS serverless services to ingest telemetry, maintain the latest device state, detect sustained temperature excursions, raise notifications, identify silent devices, and present operational data in a React dashboard.

The target storage range used by the project is **2°C to 8°C**.

## Project at a glance

- **Telemetry ingestion:** HTTP API Gateway endpoint backed by an AWS Lambda function.
- **Persistence:** DynamoDB tables for fridge state, readings, and incidents.
- **Alerting:** Amazon SNS for initial incident, stale-device, and escalation notifications.
- **Scheduled checks:** EventBridge invokes a watchdog Lambda every five minutes.
- **Dashboard:** React + Vite static application hosted in a private S3 bucket and delivered through CloudFront.
- **Infrastructure:** Terraform is used for infrastructure management.
- **Reports:** JSON daily summaries and CSV export are exposed through the API.

## Current implementation snapshot

The AWS environment has been deployed and the dashboard has been observed loading from CloudFront. The daily report JSON and CSV endpoints have also been exercised. A full end-to-end validation of every incident and failure scenario is still pending.

The current daily report calculates compliance from the readings counted in its scan. It is **sample-based compliance**, not a continuous safe-time calculation. The current report does not calculate Mean Kinetic Temperature (MKT) or longest breach duration. See [Implementation status](docs/implementation-status.md).

The API's current ingestion route is `POST /`. The project proposal originally described `POST /readings`; use the deployed route documented in [API reference](docs/api-reference.md) when working with the present deployment.

## Documentation

- [Comprehensive project report](docs/project-report.md) — informal, detailed explanation for project members.
- [Architecture and data flow](docs/architecture.md) — component responsibilities and event flows.
- [API reference](docs/api-reference.md) — implemented routes and request/response shapes.
- [Deployment and operations](docs/deployment-and-operations.md) — AWS environment notes and safe operating steps.
- [Testing plan and viva notes](docs/testing-and-viva.md) — validation checklist, known limitations, and presentation topics.
- [Implementation status](docs/implementation-status.md) — deployed, verified, and pending items.

## Repository status

This initial repository commit contains project documentation. The application source, Terraform configuration, simulator source, and dashboard source have **not yet been added to this GitHub repository**. The deployed AWS resources and the files used to deploy them are separate from this documentation-only commit.

## Important limitations

ColdPulse is an academic prototype, not a certified medical-device monitoring product. It does not replace calibrated sensors, validated storage equipment, regulated quality-management processes, or an approved vaccine cold-chain monitoring solution. Alert delivery, connectivity, time synchronization, and data completeness must be validated before any real-world use.

The current AWS deployment was created in an AWS Academy lab environment. Lab resources may be reset or removed when the lab ends or expires; do not assume the public dashboard or API will remain available indefinitely.

## Configuration and secrets

Do not commit AWS credentials, access keys, session tokens, Terraform state files, private contact details, or environment-specific secrets. Keep deployment-specific values in environment configuration and protect Terraform state.

## Project team

This repository intentionally omits personal phone numbers, email addresses, and student identifiers from the public-facing documentation.
