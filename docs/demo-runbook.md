# ColdPulse — Live Demo Runbook

This runbook is for the current AWS Academy account `891377315656` in `us-east-1`. The current deployment uses:

- API Gateway: `https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com`
- Dashboard: `https://d1zyvt9b5zjxe.cloudfront.net`
- CloudFront distribution: `E2T5765J1O7L63`
- Dashboard S3 bucket: `coldpulse-dashboard-891377315656`

These values are environment-specific. Re-check them if AWS Academy assigns a different account.

## 1. Tomorrow: minimum startup routine

1. Open AWS Academy Learner Lab and click **Start Lab**. Wait for the AWS indicator to turn green.
2. Do **not** click **Reset**.
3. Open CloudShell in `us-east-1`.
4. Go to the project folder:

```bash
cd ~/ColdPulse
```

CloudShell home storage normally persists between sessions in the same account and Region. If the folder is missing, clone the repository:

```bash
git clone https://github.com/kiratpreet3108/ColdPulse.git
cd ~/ColdPulse
```

5. Run the one-command preflight:

```bash
bash scripts/pre-demo-check.sh
```

The script checks the AWS account ID, DynamoDB tables, Lambda function state, API Gateway, S3 bucket, CloudFront distribution, and read-only API endpoints.

**Expected account:** `891377315656`. If the script reports a different account, stop and inspect the account/resources before running any deployment command.

If the existing resources are present and the dashboard URL opens, you do not need to install Terraform, run `terraform apply`, rebuild React, or upload the S3 files again just to demonstrate the project.

## 2. Open these browser tabs

1. Live dashboard: https://d1zyvt9b5zjxe.cloudfront.net
2. GitHub repository: https://github.com/kiratpreet3108/ColdPulse
3. AWS Console in `us-east-1` (Lambda, DynamoDB, API Gateway, SNS, EventBridge, CloudFront)
4. SNS notification inbox, if showing email delivery

## 3. What is a spike versus a confirmed breach incident?

The configured safe band is 2°C–8°C.

- **SPIKE_SUSPECT:** a reading is outside the safe band, but the system has not yet seen evidence that the excursion lasted five minutes.
- **BREACH:** a later out-of-range reading arrives at least 300 seconds after the recorded breach start, confirming the configured sustained-breach threshold.
- **OPEN incident:** at that confirmation point, the ingestion Lambda creates an incident record and attempts to publish the initial SNS alert.

A single 10°C or 10.5°C reading is only one sample. It does not, on its own, prove that the refrigerator stayed outside the safe band for five minutes. Both 10°C and 10.5°C are out of range; the incident decision is based on duration, not on the difference between those two numbers.

The ingestion logic is request-driven: another out-of-range reading must arrive to evaluate elapsed time. EventBridge's watchdog is for stale-fridge detection and escalation; it does not create the initial temperature-breach incident.

## 4. Recommended short live demo

Use simulated test fridge IDs only, never a real vaccine refrigerator/device ID.

### A. Show a normal fridge

```bash
COLDPULSE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/" \
python3 simulator/simulator.py --scenario normal --fridge FRIDGE-001
```

Expected status: `HEALTHY`.

### B. Show multiple fridges

A fridge card is created when the backend receives a reading for a new `fridgeId`. There is no separate “create fridge” screen or API in the current dashboard; different IDs produce separate fridge-state records.

```bash
COLDPULSE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/" \
python3 simulator/simulator.py --scenario multi-fridge
```

This sends one normal reading for each of `FRIDGE-DASH-002` and `FRIDGE-DASH-003`. Since the current deployment already has `FRIDGE-DASH-001`, the dashboard should then show three separate fridge cards after its automatic refresh (about ten seconds) or a manual refresh.

### C. Show a short spike (no incident yet)

```bash
COLDPULSE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/" \
python3 simulator/simulator.py --scenario spike --fridge FRIDGE-SPIKE-TEST
```

Expected status: `SPIKE_SUSPECT`. Explain that one out-of-range reading does not yet establish a sustained breach.

### D. Show a confirmed breach and incident

The dashboard's **Breach Test · 10.5°C** button has been updated in the source to use a separate `FRIDGE-DEMO-001` test fridge. It sends:
1. A safe baseline reading with a demo timestamp seven minutes in the past.
2. An out-of-range 10°C reading six minutes in the past.
3. A second out-of-range 10.5°C reading at the current time.

This is a classroom simulation shortcut to exercise the five-minute duration rule quickly; it is not a substitute for real-time sensor cadence. The final API response should show `BREACH` and `incidentCreated: true` on a clean test fridge.

The CLI simulator has the same updated `breach` scenario:

```bash
COLDPULSE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/" \
python3 simulator/simulator.py --scenario breach --fridge FRIDGE-DEMO-001
```

Then show the dashboard's OPEN incident row. If needed, verify via API:

```bash
API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com"
curl -s "$API_URL/fridges"
curl -s "$API_URL/incidents"
```

### E. Acknowledge and recover

1. Click **Acknowledge** on the open incident. The incident should become `ACKNOWLEDGED`.
2. Run a safe recovery reading:

```bash
COLDPULSE_API_URL="https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com/" \
python3 simulator/simulator.py --scenario recovery --fridge FRIDGE-DEMO-001
```

3. Refresh the dashboard. The fridge should return to `HEALTHY`; the incident should appear in resolved history according to the current ingestion logic.

## 5. Dashboard walkthrough

Show these sections:
1. Summary cards and safe range.
2. Fridge cards for multiple IDs.
3. Temperature history chart.
4. Daily compliance report and CSV export.
5. Incident management: OPEN, ACKNOWLEDGED and RESOLVED.
6. Recent readings and simulator controls.

The daily report currently calculates sample-based compliance from recorded readings. It is not a time-weighted safe-storage percentage, and it does not currently calculate MKT or longest breach duration.

## 6. What not to wait for during a short demo

- A fridge becomes stale after more than ten minutes without a reading; the watchdog runs every five minutes.
- An OPEN or ACKNOWLEDGED incident is eligible for escalation after more than 30 minutes; the watchdog runs every five minutes.
- Explain these thresholds and show the watchdog code/configuration rather than waiting during a short presentation.

## 7. GitHub walkthrough

Open the README, then show:
- `backend/lambda_function.py`: validation, breach-duration evaluation, incident creation/resolution, API routes and reporting.
- `backend/watchdog.py`: stale detection and escalation.
- `simulator/simulator.py`: normal, spike, breach, recovery and multi-fridge simulations.
- `dashboard/src/App.jsx`: dashboard display and demonstration controls.
- `infra/`: Terraform infrastructure.
- `docs/architecture.md`, `docs/api-reference.md`, `docs/testing-and-viva.md`.

## 8. If the lab timer expires

The standard AWS Academy Learner Lab guide says that resources created in a session remain available after the session ends; **Reset** is the option that deletes configured resources. On the next day, start the lab and verify the same AWS account ID before demonstrating. If the account ID differs or the preflight reports missing resources, stop and investigate; do not run `terraform apply` blindly.
