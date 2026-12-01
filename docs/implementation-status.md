# ColdPulse — Implementation Status

*Status snapshot recorded on 1 December 2026. Re-check live AWS resources before relying on these values.*

## 1. Deployed components

| Component | Recorded status | Notes |
|---|---|---|
| DynamoDB `ColdPulse_FridgeState` | Deployed | Latest fridge status/state |
| DynamoDB `ColdPulse_Readings` | Deployed | Reading history; 90-day TTL configured |
| DynamoDB `ColdPulse_Incidents` | Deployed | Incident lifecycle records |
| SNS `ColdPulse-Temperature-Alerts` | Deployed | Email subscription confirmation observed |
| Lambda `ColdPulse-Temperature-Ingestion` | Deployed | Ingestion and dashboard API routes |
| Lambda `ColdPulse-Stale-Watchdog` | Deployed | Stale detection and escalation checks |
| EventBridge `ColdPulse-Watchdog-Schedule` | Deployed | Every five minutes |
| API Gateway `ColdPulse-API` | Deployed | HTTP API; base URL recorded in API reference |
| Private S3 dashboard bucket | Deployed | Public access blocked |
| CloudFront distribution | Deployed at last recorded check | Confirm live domain/status in AWS |
| React dashboard | Built and served | Dashboard observed loading and controls exercised |
| Daily report JSON | Smoke-checked | Returns reading-count-based compliance summary |
| Daily report CSV | Smoke-checked | CSV response confirmed |

## 2. Source now included in GitHub

The uploaded CloudShell archive has been reviewed and the source folders have been added:

- `backend/lambda_function.py` and its Terraform-referenced deployment ZIP.
- `backend/watchdog.py` and its Terraform-referenced deployment ZIP.
- `simulator/simulator.py`.
- `dashboard/src/App.jsx`, styling, Vite entry files, and package manifest.
- Terraform files under `infra/`.
- Root and component-level README files.

The simulator's default API URL was aligned with the active API URL used by the dashboard. Terraform state, credentials, build output, bytecode caches, backup versions, and temporary CloudShell command-output files were not added.

## 3. Implemented application behaviour

- Safe operating range is 2°C through 8°C.
- Sustained breach threshold is five minutes.
- Fridge statuses include HEALTHY, SPIKE_SUSPECT, BREACH, and STALE.
- Incident statuses include OPEN, ACKNOWLEDGED, and RESOLVED.
- Reading records use a 90-day TTL.
- Watchdog runs every five minutes.
- Fridges become stale after more than ten minutes without a reading.
- OPEN or ACKNOWLEDGED incidents are eligible for escalation after more than 30 minutes.
- SNS is used for alert notifications.
- API includes fridge, readings, incidents, acknowledgement, resolution, and daily report routes.

## 4. Smoke checks recorded

- Daily report JSON returned data.
- Daily report CSV returned valid CSV content.
- Dashboard loaded from CloudFront.
- Dashboard controls were exercised.
- SNS email subscription was confirmed.
- Watchdog Lambda was shown as Active/Successful after update.

## 5. Pending validation

- Full normal-reading scenario.
- Short transient spike does not create a confirmed incident.
- Sustained high-temperature breach creates the intended incident/initial alert.
- Low-temperature sustained breach.
- Recovery and automatic incident resolution.
- Manual acknowledgement and resolution.
- Stale detection after the threshold.
- One stale alert per stale period.
- Escalation after 30 minutes.
- One escalation per incident.
- SNS publish-failure retry path.
- Multi-fridge report correctness.
- End-to-end API/dashboard consistency.
- Restore/redeploy after AWS Academy lab restart or cleanup.

## 6. Infrastructure-as-code caveat

The Terraform source reflects the CloudShell snapshot and not every manual adjustment made during deployment. In the checked-in snapshot:

- `infra/frontend.tf` configures API Gateway CORS for POST and OPTIONS, while the dashboard also calls GET routes.
- `infra/watchdog.tf` supplies the FRIDGE_TABLE environment variable, while the watchdog source also reads INCIDENTS_TABLE and SNS_TOPIC_ARN.

The Terraform files have since been updated to include GET/POST/OPTIONS CORS, all three watchdog environment variables, and a private S3 bucket with CloudFront OAC access. The revised configuration is intended for a fresh lab account; run format, validate, and plan checks before applying.

## 7. Proposal goals not yet verified in the deployed version

| Proposal item | Current evidence/status |
|---|---|
| Scheduled EventBridge watchdog | Implemented every 5 minutes |
| Daily scheduled compliance Lambda | Not verified as deployed |
| Dedicated compliance DynamoDB table | Not present in the recorded deployed table list |
| Safe-time percentage | Not implemented in verified report; report uses reading counts |
| Longest breach duration in daily report | Not implemented in verified report |
| MKT | Not implemented in verified report |
| SMS alert delivery | Not verified; email subscription confirmed |
| Physical sensor hardware | Not implemented; readings are simulated |
| Multi-fridge swarm / 50-device test | Not verified |
| Automated end-to-end test suite | Not completed |

## 8. Repository status

The GitHub repository now contains both documentation and the core backend, simulator, dashboard, and Terraform source. Build output, dependency folders, Terraform state, local provider cache, bytecode caches, and archived `.before-*` / `.pre-*` backup versions were excluded.
