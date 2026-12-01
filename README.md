# ColdPulse

**A serverless cloud-based vaccine cold-chain monitoring and incident response system**

ColdPulse is an academic prototype that processes temperature readings from simulated vaccine refrigerators. It uses AWS managed services to store telemetry, detect sustained excursions, raise notifications, identify silent devices, and present operational data in a React dashboard.

The configured storage range is **2°C to 8°C**.

## Architecture

- API Gateway HTTP API and AWS Lambda for telemetry ingestion and dashboard endpoints.
- DynamoDB tables for fridge state, readings, and incidents.
- SNS for alert notifications.
- EventBridge invokes the watchdog Lambda every five minutes.
- React + Vite dashboard served by CloudFront from a private S3 bucket.
- Terraform manages the infrastructure where the AWS Academy role permits it.

## Repository layout

```text
ColdPulse/
├── backend/       # API Lambda, watchdog Lambda and deployment ZIPs
├── simulator/     # Python simulated sensor client
├── dashboard/     # React + Vite frontend
├── infra/         # Terraform configuration
└── docs/          # architecture, API, project, testing and operations guides
```

## Current AWS Academy deployment checkpoint

The rebuilt account is in `us-east-1`. The DynamoDB tables, ingestion/watchdog Lambda functions, SNS topic, API Gateway, EventBridge schedule, CloudFront OAC and dashboard S3 bucket have been created. Both Lambda functions reported **Active / Successful**.

The first Terraform apply stopped because the Academy role explicitly denies the S3 Object Lock configuration read. The bucket exists, but Terraform now manages it separately from the bucket resource: the S3 bucket address must be detached from Terraform state after a secure state backup. The remaining CloudFront distribution and bucket policy/dashboard publication are pending. See [Deployment and operations](docs/deployment-and-operations.md).

## Documentation

- [Project report](docs/project-report.md)
- [Architecture](docs/architecture.md)
- [API reference](docs/api-reference.md)
- [Deployment and operations](docs/deployment-and-operations.md)
- [Testing and viva](docs/testing-and-viva.md)
- [Implementation status](docs/implementation-status.md)

## Local dashboard

```bash
cd dashboard
npm install
VITE_API_URL=https://<API_ID>.execute-api.us-east-1.amazonaws.com npm run build
```

Upload the generated `dist/` contents to the private S3 bucket only after the CloudFront distribution and its restricted bucket policy are configured.

## Simulator

```bash
python simulator/simulator.py --scenario normal --fridge FRIDGE-DEMO-001
```

Available scenarios: `normal`, `spike`, `breach`, `recovery`, and `demo`. Set `COLDPULSE_API_URL` to override the simulator API endpoint. Use a test fridge identifier.

## Limitations and safety

ColdPulse is an educational prototype, not a certified medical-device monitoring product. It does not replace calibrated sensors, validated equipment, or regulated operating procedures. The current daily compliance output is sample-based rather than a continuous safe-time calculation. Full end-to-end validation is pending.

Do not commit AWS credentials, session tokens, Terraform state, `.terraform/`, `node_modules/`, or generated build output.
