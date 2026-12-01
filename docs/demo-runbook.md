# ColdPulse — Live Demo Runbook

Use this checklist for a short project demonstration. It assumes the AWS Academy Learner Lab resources still exist after the lab is restarted.

## Before the demo

1. Start the AWS Academy Learner Lab. Wait for the AWS status indicator to turn green.
2. Open the AWS Console in **US East (N. Virginia), `us-east-1`**.
3. Do not press **Reset**.
4. Open CloudShell and run the read-only checks below.

```bash
aws sts get-caller-identity

aws dynamodb list-tables --region us-east-1

aws lambda list-functions --region us-east-1 \
  --query "Functions[?starts_with(FunctionName, 'ColdPulse')].[FunctionName,State,LastUpdateStatus]" \
  --output table

aws apigatewayv2 get-apis --region us-east-1 \
  --query "Items[?Name=='ColdPulse-API'].[Name,ApiId,ApiEndpoint]" \
  --output table
```

Record the active API endpoint shown by the last command. Do not assume an old API ID or endpoint is still current.

## Open these browser tabs

1. The live ColdFront website, using the **Domain name** shown under CloudFront → Distributions in the AWS Console.
2. The GitHub repository: https://github.com/kiratpreet3108/ColdPulse
3. The AWS Console, preferably DynamoDB tables or Lambda monitoring/logs.
4. The SNS email inbox, only if you intend to show a received notification.

If the CloudFront distribution or S3 origin no longer exists after the lab restart, the dashboard will not load. Check resources first; do not immediately run Terraform apply.

## API smoke checks

In CloudShell, set the endpoint from the current API Gateway result:

```bash
export API_URL="https://<CURRENT-API-ID>.execute-api.us-east-1.amazonaws.com"
curl -i "$API_URL/fridges"
curl -i "$API_URL/readings"
curl -i "$API_URL/incidents"
curl -i "$API_URL/reports/daily"
```

Replace the placeholder with the endpoint printed by `get-apis`. A JSON response with an empty `items` list is still a successful response if no readings/incidents exist yet.

## Dashboard walkthrough

On the CloudFront dashboard, show these sections in order:

1. Monitoring summary cards (fridges, healthy, breaches, stale, suspected spikes, incidents).
2. Fridge cards and current status.
3. Historical temperature chart.
4. Daily Compliance Report, date selector, per-fridge breakdown, and CSV export.
5. Incident Management (open/acknowledged incidents and resolved history).
6. Recent Readings.
7. Demo controls.

Allow the dashboard's automatic refresh to update after sending a reading.

## Send a normal reading

The archived CloudShell simulator has an older hardcoded API URL. Update it to the active endpoint before use:

```bash
cd ~/coldpulse
sed -i "s|^API_URL = .*|API_URL = \"$API_URL/\"|" simulator/simulator.py
grep API_URL simulator/simulator.py
python simulator/simulator.py --scenario normal --fridge FRIDGE-DEMO-001
```

The expected response/state is HEALTHY for a reading of 5°C. Refresh the dashboard or wait for its automatic refresh.

## Demonstrate a breach and recovery

Use a **test fridge ID**, never a real vaccine refrigerator/device ID.

```bash
python simulator/simulator.py --scenario breach --fridge FRIDGE-DEMO-001
```

The breach scenario sends two out-of-range readings with timestamps approximately six minutes and one minute in the past. This is a demo shortcut to exercise the five-minute sustained-breach logic without waiting five minutes. It is not a substitute for testing real-time sensor timing.

Then:
1. Refresh the dashboard and show the BREACH state and new OPEN incident.
2. Use **Acknowledge** on the incident if that action is available.
3. Run a recovery reading:

```bash
python simulator/simulator.py --scenario recovery --fridge FRIDGE-DEMO-001
```

4. Refresh and show that the fridge returns to HEALTHY and the incident appears in resolved history, according to the current ingestion logic.
5. Show the matching SNS email notification if one arrives.

## What not to try during a short demo

- Stale detection requires more than 10 minutes without a new reading, then a watchdog run (scheduled every five minutes).
- Escalation requires an OPEN or ACKNOWLEDGED incident to remain unresolved for more than 30 minutes, then a watchdog run.
- Do not wait for these during a short presentation unless you prepared the scenario earlier. Explain the thresholds and show the watchdog code/configuration in GitHub instead.
- Do not run `terraform apply` or `terraform destroy` during the live demonstration. The checked-in Terraform snapshot needs reconciliation with manual changes in the live AWS lab.

## What to show on GitHub

Open the repository README first, then show:
- `backend/lambda_function.py` — ingestion, status evaluation, API routes and daily report.
- `backend/watchdog.py` — stale detection and escalation.
- `simulator/simulator.py` — generated temperature readings.
- `dashboard/src/App.jsx` and `dashboard/src/App.css` — React dashboard.
- `infra/` — infrastructure-as-code files (explain the documented snapshot caveats).
- `docs/architecture.md`, `docs/api-reference.md`, `docs/project-report.md`, and `docs/testing-and-viva.md`.

GitHub is the source-code/documentation walkthrough. The live system is shown separately using the CloudFront dashboard and AWS Console.

## If something does not open

- **Dashboard unavailable:** check the CloudFront distribution status and S3 bucket in the AWS Console. The lab may have expired or a resource may have been removed.
- **API call fails:** confirm region, API endpoint, Lambda state, API integration, and CloudWatch logs.
- **Dashboard loads but shows no data:** call `/fridges`, `/readings`, and `/incidents` directly; check the dashboard's configured API endpoint and browser network console.
- **Notifications missing:** confirm the SNS topic subscription is verified and inspect the ingestion/watchdog Lambda logs.

Do not claim a component passed a test unless you have observed its result. Capture a screenshot or response for each scenario you successfully demonstrate.
