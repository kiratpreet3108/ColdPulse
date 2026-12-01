# ColdPulse Dashboard

The ColdPulse frontend is **implemented and deployed**. It is a React 19 + Vite single-page application for vaccine cold-chain monitoring.

## Live deployment

- Dashboard URL: https://d1zyvt9b5zjxe.cloudfront.net
- API base URL: `https://lg5giyf8hb.execute-api.us-east-1.amazonaws.com`
- Hosting: private S3 bucket behind CloudFront Origin Access Control (OAC)

The production build was uploaded to the private S3 bucket and served through CloudFront. The S3 bucket is not public.

## Dashboard capabilities

- Live fridge cards and current status.
- Summary counts for healthy, suspected, breach, stale, and open incidents.
- Historical temperature chart and recent readings.
- Incident register with acknowledgement and resolution actions.
- Daily compliance report with date selection and CSV export.
- Demo controls for normal, spike, breach, and recovery scenarios.

A fridge card is created when the backend receives a reading with a new `fridgeId`; the current UI does not include a separate fridge-registration form.

## Development

```bash
npm install --include=optional
npm run dev
```

## Production build

Set the API endpoint at build time using Vite's environment variable:

```bash
VITE_API_URL="https://<API_ID>.execute-api.us-east-1.amazonaws.com" npm run build
```

Vite writes the production files to `dist/`.

## Publish an updated build

After building, upload the files to the private S3 bucket and invalidate the CloudFront cache. For the current lab account:

```bash
aws s3 sync dist/ s3://coldpulse-dashboard-891377315656/
aws cloudfront create-invalidation \
  --distribution-id E2T5765J1O7L63 \
  --paths "/*"
```

Wait for invalidation to complete, then hard-refresh the browser.

See the root README and `docs/` for system architecture, API details, known limitations, and the demonstration runbook.
